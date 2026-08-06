"""
Uso:
    python img_border.py <ruta_carpeta_entrada> [<ruta_carpeta_salida>]
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import splev, splprep

# ─────────────────────────────────────────────────────────────────────────
# Configuración global
# ─────────────────────────────────────────────────────────────────────────

BLUR_RADIUS = 0  # 0 = sin suavizado
THRESHOLD = 0  # umbral para separar el seno del fondo negro puro

WIDTH_SAMPLE = 20  # ancho (en píxeles) de la franja rectificada
RECTIFIED_WIDTH = 0  # 0 = usar el número de puntos detectados en el contorno
SPLINE_SMOOTHNESS = 0  # factor de suavizado `s` de splprep
POINT_STRIDE = 10  # cada cuántos puntos del contorno se conserva uno


# ─────────────────────────────────────────────────────────────────────────
# pipeline
# ─────────────────────────────────────────────────────────────────────────


def get_largest_contour(
    mask: np.ndarray,
    mode: int = cv2.RETR_EXTERNAL,
    method: int = cv2.CHAIN_APPROX_NONE,
) -> np.ndarray | None:
    """Retorna el contorno más grande de la máscara (o None si no hay)."""
    contours, _ = cv2.findContours(mask, mode, method)
    if not contours:
        return None
    return max(contours, key=cv2.contourArea)


def threshold_mask(image: np.ndarray) -> np.ndarray:
    """
    Etapa 1: umbral binario crudo.
    (Suavizado opcional + umbralización, sin selección de objeto).
    """
    if BLUR_RADIUS > 0:
        kernel_size = BLUR_RADIUS * 2 + 1
        image = cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)

    _, mask = cv2.threshold(image, THRESHOLD, 255, cv2.THRESH_BINARY)
    return mask


def build_mask(image: np.ndarray) -> np.ndarray:
    """
    Etapa 2: máscara sólida final.
    Igual a `build_mask` del notebook: umbraliza y se queda únicamente
    con el contorno más grande, relleno por completo.
    """
    mask = threshold_mask(image)

    largest_contour = get_largest_contour(mask, method=cv2.CHAIN_APPROX_SIMPLE)
    if largest_contour is None:
        return mask

    solid_mask = np.zeros_like(mask)
    cv2.drawContours(solid_mask, [largest_contour], -1, 255, cv2.FILLED)
    return solid_mask


def detect_borders(mask: np.ndarray) -> np.ndarray:
    """Etapa 3: contorno exterior (1px) de una máscara sólida."""
    largest_contour = get_largest_contour(mask)
    edge = np.zeros_like(mask)
    if largest_contour is not None:
        cv2.drawContours(edge, [largest_contour], -1, 255, 1)
    return edge


@dataclass
class SplineData:
    points: np.ndarray  # puntos del contorno usados para ajustar la spline
    x_spline: np.ndarray
    y_spline: np.ndarray
    nx: np.ndarray
    ny: np.ndarray
    map_x: np.ndarray  # coordenadas X exactas muestreadas por remap
    map_y: np.ndarray  # coordenadas Y exactas muestreadas por remap
    n_points: int
    width_sample: int


def compute_spline_data(
    mask: np.ndarray,
    n_points: int,
    width_sample: int,
) -> SplineData:
    """
    Reproduce paso a paso la preparación que hace `extract_border` del
    notebook antes del `cv2.remap`, para poder reutilizar exactamente los
    mismos puntos/normales tanto en la rectificación final como en la
    visualización de las etapas 4 y 5.
    """
    largest_contour = get_largest_contour(mask)
    if largest_contour is None:
        raise ValueError("No se encontró ningún contorno en la máscara.")

    points = largest_contour.reshape(-1, 2)
    height, width = mask.shape
    margin = 2

    points = np.array(
        [
            (px, py)
            for px, py in points
            if margin < px < (width - margin) and margin < py < (height - margin)
        ],
        dtype=np.float32,
    )

    total_raw_points = len(points)
    if total_raw_points < 4:
        raise ValueError("No hay suficientes puntos de contorno tras filtrar los bordes.")

    if POINT_STRIDE > 1:
        points = points[::POINT_STRIDE]

    if len(points) < 4:
        raise ValueError("No hay suficientes puntos de contorno tras la decimación.")

    if points[0, 1] > points[-1, 1]:
        points = points[::-1]

    if n_points == 0:
        n_points = total_raw_points

    x_points = points[:, 0]
    y_points = points[:, 1]

    try:
        tck, _ = splprep([x_points, y_points], s=SPLINE_SMOOTHNESS)
    except Exception as exc:
        raise ValueError(
            "Contorno inválido para la spline. La máscara puede estar tocando el borde de la imagen."
        ) from exc

    u_new = np.linspace(0, 1, n_points)
    x_spline, y_spline = splev(u_new, tck)
    dx, dy = splev(u_new, tck, der=1)

    magnitudes = np.sqrt(dx**2 + dy**2)
    magnitudes[magnitudes == 0] = 1.0

    tx, ty = dx / magnitudes, dy / magnitudes
    nx, ny = -ty, tx

    middle = width_sample // 2
    offsets = np.arange(-middle, middle + (width_sample % 2))

    map_x = np.zeros((width_sample, n_points), dtype=np.float32)
    map_y = np.zeros((width_sample, n_points), dtype=np.float32)

    for index, offset in enumerate(offsets):
        map_x[index, :] = x_spline + nx * offset
        map_y[index, :] = y_spline + ny * offset

    return SplineData(
        points=points,
        x_spline=np.asarray(x_spline),
        y_spline=np.asarray(y_spline),
        nx=nx,
        ny=ny,
        map_x=map_x,
        map_y=map_y,
        n_points=n_points,
        width_sample=width_sample,
    )


def rectify_from_spline(image: np.ndarray, spline_data: SplineData) -> np.ndarray:
    """Aplica el `cv2.remap` final con las coordenadas ya calculadas."""
    return cv2.remap(
        image,
        spline_data.map_x,
        spline_data.map_y,
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
    )


def extract_border(
    mask: np.ndarray,
    image: np.ndarray,
    n_points: int,
    width_sample: int,
) -> np.ndarray:
    """
    Idéntico a `extract_border` del notebook: calcula la spline y rectifica
    la imagen. Se conserva como función independiente por si solo se
    necesita la imagen rectificada final (sin las etapas del pipeline).
    """
    spline_data = compute_spline_data(mask, n_points, width_sample)
    return rectify_from_spline(image, spline_data)


# ─────────────────────────────────────────────────────────────────────────
# Visualización de cada etapa
# ─────────────────────────────────────────────────────────────────────────


def stage_spline(border: np.ndarray, spline_data: SplineData) -> np.ndarray:
    """Etapa 4: puntos de la spline dibujados sobre el borde. Devuelve BGR."""
    canvas = cv2.cvtColor(border, cv2.COLOR_GRAY2BGR)
    xs = spline_data.x_spline.astype(int)
    ys = spline_data.y_spline.astype(int)
    h, w = border.shape
    for x, y in zip(xs, ys):
        if 0 <= y < h and 0 <= x < w:
            cv2.circle(canvas, (x, y), 1, (0, 0, 255), -1)  # rojo
    return canvas


def stage_pixels(image: np.ndarray, spline_data: SplineData) -> np.ndarray:
    """
    Etapa 5: píxeles REALES muestreados por `cv2.remap` (los mismos
    map_x/map_y usados en la rectificación), superpuestos en cian sobre
    el original. Devuelve BGR.
    """
    canvas = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    h, w = image.shape
    xs = np.rint(spline_data.map_x).astype(int)
    ys = np.rint(spline_data.map_y).astype(int)
    valid = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    canvas[ys[valid], xs[valid]] = (255, 200, 0)  # cian
    return canvas


def stage_original_border(image: np.ndarray, border: np.ndarray) -> np.ndarray:
    """Etapa 6: original con el borde superpuesto en verde. Devuelve BGR."""
    canvas = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    canvas[border > 0] = (0, 255, 0)  # verde
    return canvas


def stage_original_spline(image: np.ndarray, spline_data: SplineData) -> np.ndarray:
    """Etapa 7: original con la curva de la spline superpuesta en rojo (sin el borde)."""
    canvas = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    xs = spline_data.x_spline.astype(int)
    ys = spline_data.y_spline.astype(int)
    h, w = image.shape
    for x, y in zip(xs, ys):
        if 0 <= y < h and 0 <= x < w:
            cv2.circle(canvas, (x, y), 1, (0, 0, 255), -1)  # rojo
    return canvas


# ─────────────────────────────────────────────────────────────────────────
# Procesamiento de carpeta
# ─────────────────────────────────────────────────────────────────────────

STAGE_FOLDERS = {
    "mascara": "01_mascara",
    "mascara_rellena": "02_mascara_rellena",
    "borde": "03_borde",
    "spline": "04_spline",
    "pixeles": "05_pixeles",
    "original_borde": "06_original_borde",
    "original_spline": "07_original_spline",
}


def process_folder(folder_path: Path, output_root: Path | None = None) -> dict[str, int]:
    """
    Procesa todas las imágenes de `folder_path` y guarda:
      - La rectificación final como salida normal, en `<output_root>/rectified`.
      - Cada etapa intermedia del pipeline, cada una en su propia carpeta,
        dentro de `<output_root>/pipeline/<etapa>`.
    """
    output_root = output_root or folder_path.parent / (folder_path.name + "_out")

    rectified_folder = output_root / "rectified"
    rectified_folder.mkdir(parents=True, exist_ok=True)

    pipeline_folders: dict[str, Path] = {}
    for key, subfolder in STAGE_FOLDERS.items():
        stage_folder = output_root / "pipeline" / subfolder
        stage_folder.mkdir(parents=True, exist_ok=True)
        pipeline_folders[key] = stage_folder

    total = 0
    processed = 0
    errors = 0

    for file in sorted(folder_path.iterdir()):
        if not file.is_file():
            continue
        total += 1

        try:
            image = np.array(Image.open(file).convert("L"), dtype=np.uint8)

            # Etapas 1-2: máscaras
            mask_raw = threshold_mask(image)
            mask_solid = build_mask(image)

            # Etapa 3: borde
            border = detect_borders(mask_solid)

            # Datos de spline compartidos entre la rectificación final y las
            # etapas 4-5, para garantizar que la visualización sea
            # exactamente lo que hace la rectificación real.
            spline_data = compute_spline_data(
                mask_solid, n_points=RECTIFIED_WIDTH, width_sample=WIDTH_SAMPLE
            )
            rectified = rectify_from_spline(image, spline_data)

            # Etapa 4: spline
            spline_img = stage_spline(border, spline_data)

            # Etapa 5: píxeles muestreados
            pixels_img = stage_pixels(image, spline_data)

            # Etapa 6: original + borde
            original_border_img = stage_original_border(image, border)

            # Etapa 7: original + spline
            original_spline_img = stage_original_spline(image, spline_data)

            # ── Guardado ──
            stem = file.stem

            Image.fromarray(rectified).save(rectified_folder / f"{stem}_rectified.png")

            Image.fromarray(mask_raw).save(pipeline_folders["mascara"] / f"{stem}_mascara.png")
            Image.fromarray(mask_solid).save(
                pipeline_folders["mascara_rellena"] / f"{stem}_mascara_rellena.png"
            )
            Image.fromarray(border).save(pipeline_folders["borde"] / f"{stem}_borde.png")
            Image.fromarray(cv2.cvtColor(spline_img, cv2.COLOR_BGR2RGB)).save(
                pipeline_folders["spline"] / f"{stem}_spline.png"
            )
            Image.fromarray(cv2.cvtColor(pixels_img, cv2.COLOR_BGR2RGB)).save(
                pipeline_folders["pixeles"] / f"{stem}_pixeles.png"
            )
            Image.fromarray(cv2.cvtColor(original_border_img, cv2.COLOR_BGR2RGB)).save(
                pipeline_folders["original_borde"] / f"{stem}_original_borde.png"
            )
            Image.fromarray(cv2.cvtColor(original_spline_img, cv2.COLOR_BGR2RGB)).save(
                pipeline_folders["original_spline"] / f"{stem}_original_spline.png"
            )

            processed += 1
            print(f"Procesado: {file.name}")

        except Exception as exc:
            errors += 1
            print(f"Error procesando ({file.name}): {exc}")

    return {"total": total, "processed": processed, "errors": errors}


# ─────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python img_border.py <ruta_carpeta_entrada> [<ruta_carpeta_salida>]")
        sys.exit(1)

    folder = Path(sys.argv[1])
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    if not folder.is_dir():
        print(f"Error: '{folder}' no es un directorio válido.")
        sys.exit(1)

    stats = process_folder(folder, output)
    print(
        f"\nTotal: {stats['total']} | Procesadas: {stats['processed']} | "
        f"Errores: {stats['errors']}"
    )
