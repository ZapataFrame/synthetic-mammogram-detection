#!/usr/bin/env python3

from pathlib import Path
import argparse

import numpy as np
from PIL import Image
from tqdm import tqdm


def crop_image(img: Image.Image, side: str, threshold: int = 0) -> Image.Image:
    """Recorta columnas vacías de una imagen."""

    arr = np.array(img)

    # Convertir RGB/RGBA a intensidad
    if arr.ndim == 3:
        arr_gray = arr[..., :3].sum(axis=2)
    else:
        arr_gray = arr

    # Suma de cada columna
    col_sum = arr_gray.sum(axis=0)

    # Columnas que contienen información
    cols = np.where(col_sum > threshold)[0]

    if len(cols) == 0:
        return img.copy()

    first = cols[0]
    last = cols[-1] + 1

    if side == "left":
        box = (first, 0, img.width, img.height)

    elif side == "right":
        box = (0, 0, last, img.height)

    elif side == "both":
        box = (first, 0, last, img.height)

    else:
        raise ValueError(f"Lado inválido: {side}")

    return img.crop(box)


def process_image(
    input_path: Path,
    output_path: Path,
    side: str,
    threshold: int,
):
    try:
        with Image.open(input_path) as img:
            cropped = crop_image(img, side, threshold)

            output_path.parent.mkdir(parents=True, exist_ok=True)
            cropped.save(output_path)

    except Exception as e:
        tqdm.write(f"ERROR: {input_path}\n       {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Recorta columnas vacías de imágenes PNG."
    )

    parser.add_argument(
        "folder",
        type=Path,
        help="Carpeta de entrada."
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Carpeta de salida. Si se omite, se utiliza el padre de la carpeta de entrada."
    )

    parser.add_argument(
        "--side",
        choices=["left", "right", "both"],
        default="left",
        help="Lado desde donde recortar."
    )

    parser.add_argument(
        "--threshold",
        type=int,
        default=0,
        help="Suma mínima para considerar que una columna contiene información."
    )

    args = parser.parse_args()

    input_dir = args.folder.resolve()

    if not input_dir.is_dir():
        parser.error(f"No existe el directorio: {input_dir}")

    if args.output is None:
        output_dir = input_dir.parent.resolve()
        output_dir = output_dir / (input_dir.name + "_recortadas")
    else:
        output_dir = args.output.resolve()

    images = sorted(input_dir.rglob("*.png"))

    if not images:
        print("No se encontraron imágenes PNG.")
        return

    print(f"Entrada : {input_dir}")
    print(f"Salida  : {output_dir}")
    print(f"Imágenes: {len(images)}")
    print()

    for img_path in tqdm(
        images,
        desc="Procesando",
        unit="img",
        dynamic_ncols=True,
    ):
        # Mantener la estructura de carpetas
        relative = img_path.relative_to(input_dir)
        output_path = output_dir / relative

        process_image(
            img_path,
            output_path,
            args.side,
            args.threshold,
        )

    print("\nProceso finalizado.")


if __name__ == "__main__":
    main()
