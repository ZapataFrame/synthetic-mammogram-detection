import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageTk

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif"}

# Altura máxima de cada panel en pantalla
PANEL_MAX_H = 600

# Valores por defecto
DEFAULT_BLUR = 0
DEFAULT_THRESHOLD = 0


# ── Pipeline  ─────────────────────────────


def get_largest_contour(
    mask: np.ndarray,
    mode: int = cv2.RETR_EXTERNAL,
    method: int = cv2.CHAIN_APPROX_NONE,p
) -> np.ndarray:
    """
    Retorna el contorno más grande de la máscara.
    """
    contours, _ = cv2.findContours(mask, mode, method)
    if contours:
        return max(contours, key=cv2.contourArea)
    return np.array([])


def threshold_mask(image: np.ndarray, blur: int, threshold: int) -> np.ndarray:
    """
    Etapa 1: umbral binario crudo (idéntico a threshold_mask en img_border.py).
    Suavizado opcional + umbralización, SIN morfología y SIN selección de objeto.
    """
    if blur > 0:
        ksize = blur * 2 + 1
        image = cv2.GaussianBlur(image, (ksize, ksize), 0)

    _, mask = cv2.threshold(image, threshold, 255, cv2.THRESH_BINARY)
    return mask


def build_mask(mask_raw: np.ndarray) -> np.ndarray:
    """
    Etapa 2: máscara sólida final (idéntico a build_mask en img_border.py).
    Se queda únicamente con el contorno más grande de la máscara cruda,
    relleno por completo. Sin morfología.
    """
    largest = get_largest_contour(mask_raw, method=cv2.CHAIN_APPROX_SIMPLE)
    mask_fill = np.zeros_like(mask_raw)
    if largest.size > 0:
        cv2.drawContours(mask_fill, [largest], -1, 255, cv2.FILLED)
    return mask_fill


def detect_borders(mask: np.ndarray) -> np.ndarray:
    """
    Recibe una máscara sólida y retorna el contorno exterior como imagen binaria.
    """
    largest = get_largest_contour(mask)
    edge = np.zeros_like(mask)
    if largest.size > 0:
        cv2.drawContours(edge, [largest], -1, 255, 1)
    return edge


def run_pipeline(
    image: np.ndarray,
    blur: int,
    threshold: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Ejecuta el pipeline completo y retorna las tres etapas intermedias:
      - mask_raw  : umbral binario crudo (sin morfología)
      - mask_fill : máscara sólida final (contorno más grande, rellenado)
      - edge      : contorno de la máscara sólida

    Mantiene paridad EXACTA con img_border.py (threshold_mask + build_mask).
    """
    mask_raw = threshold_mask(image, blur, threshold)
    mask_fill = build_mask(mask_raw)
    edge = detect_borders(mask_fill)
    return mask_raw, mask_fill, edge


# ── Helpers ───────────────────────────────────────────────────────────────────


def load_image(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("L"), dtype=np.uint8)


def to_photoimage(arr: np.ndarray, max_h: int = PANEL_MAX_H) -> ImageTk.PhotoImage:
    """
    Escala el array al alto máximo y lo convierte a PhotoImage para tkinter.
    """
    h = arr.shape[0]
    if h > max_h:
        scale = max_h / h
        new_w = int(arr.shape[1] * scale)
        arr = cv2.resize(arr, (new_w, max_h), interpolation=cv2.INTER_AREA)

    return ImageTk.PhotoImage(Image.fromarray(arr))


def unique_destination(path: Path) -> Path:
    """
    Retorna una ruta libre para evitar sobrescribir archivos al mover.
    Ejemplo:
        imagen.png
        imagen_1.png
        imagen_2.png
    """
    if not path.exists():
        return path

    counter = 1
    while True:
        candidate = path.with_name(f"{path.stem}_{counter}{path.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def open_path_in_file_explorer(path: Path) -> None:
    """
    Abre el explorador de archivos intentando seleccionar la imagen actual.
    Compatible con Windows, macOS y Linux.
    """
    path = path.resolve()

    if sys.platform.startswith("win"):
        subprocess.Popen(["explorer", "/select,", str(path)])
        return

    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])
        return

    # Linux: algunos exploradores permiten seleccionar archivo; si no, abre carpeta.
    commands = [
        ["nautilus", "--select", str(path)],
        ["dolphin", "--select", str(path)],
        ["nemo", str(path.parent)],
        ["thunar", str(path.parent)],
        ["pcmanfm", str(path.parent)],
        ["xdg-open", str(path.parent)],
    ]

    for command in commands:
        if shutil.which(command[0]):
            subprocess.Popen(command)
            return

    raise RuntimeError("No se encontró un explorador de archivos compatible.")


# ── GUI ───────────────────────────────────────────────────────────────────────


def run_gui(paths: list[Path]) -> None:
    state = {
        "idx": 0,
        "image": load_image(paths[0]),
    }

    root = tk.Tk()
    root.title("Segmentación Mamaria — Pipeline Tuner")
    root.resizable(True, True)

    # ── Paneles de imagen ─────────────────────────────────────────────────────
    img_frame = tk.Frame(root, bg="#1e1e1e")
    img_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(8, 0))

    def make_panel(parent: tk.Frame, title: str) -> tk.Label:
        col = tk.Frame(parent, bg="#1e1e1e")
        col.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=4)

        tk.Label(
            col,
            text=title,
            bg="#1e1e1e",
            fg="#cccccc",
            font=("sans-serif", 10, "bold"),
        ).pack()

        lbl = tk.Label(col, bg="#1e1e1e")
        lbl.pack()

        return lbl

    lbl_orig = make_panel(img_frame, "1. Original")
    lbl_mask = make_panel(img_frame, "2. Máscara")
    lbl_fill = make_panel(img_frame, "3. Rellenado")
    lbl_edge = make_panel(img_frame, "4. Borde")

    # Referencias para evitar que el GC de Python libere los PhotoImage
    photos: dict[str, ImageTk.PhotoImage] = {}

    def update_panels(*_) -> None:
        image = state["image"]

        if image is None:
            return

        blur = blur_var.get()
        threshold = thresh_var.get()

        mask_raw, mask_fill, edge = run_pipeline(image, blur, threshold)

        photos["orig"] = to_photoimage(image)
        photos["mask"] = to_photoimage(mask_raw)
        photos["fill"] = to_photoimage(mask_fill)
        photos["edge"] = to_photoimage(edge)

        lbl_orig.config(image=photos["orig"])
        lbl_mask.config(image=photos["mask"])
        lbl_fill.config(image=photos["fill"])
        lbl_edge.config(image=photos["edge"])

    # ── Controles / Sliders ───────────────────────────────────────────────────
    ctrl_frame = tk.Frame(root, bg="#2d2d2d", pady=8)
    ctrl_frame.pack(fill=tk.X, padx=8, pady=4)

    def slider_row(
        parent: tk.Frame,
        label: str,
        var: tk.IntVar,
        from_: int,
        to: int
    ) -> None:
        row = tk.Frame(parent, bg="#2d2d2d")
        row.pack(fill=tk.X, padx=12, pady=2)

        tk.Label(
            row,
            text=label,
            width=24,
            anchor="w",
            bg="#2d2d2d",
            fg="#cccccc",
        ).pack(side=tk.LEFT)

        tk.Scale(
            row,
            variable=var,
            from_=from_,
            to=to,
            orient=tk.HORIZONTAL,
            length=340,
            bg="#2d2d2d",
            fg="#cccccc",
            highlightthickness=0,
            troughcolor="#555",
            command=update_panels,
        ).pack(side=tk.LEFT)

        tk.Label(
            row,
            textvariable=var,
            width=4,
            bg="#2d2d2d",
            fg="#ffffff",
        ).pack(side=tk.LEFT)

    blur_var = tk.IntVar(value=DEFAULT_BLUR)
    thresh_var = tk.IntVar(value=DEFAULT_THRESHOLD)

    slider_row(ctrl_frame, "Blur  (0 = sin blur)", blur_var, 0, 15)
    slider_row(ctrl_frame, "Threshold", thresh_var, 0, 255)

    # ── Navegación y acciones ─────────────────────────────────────────────────
    nav_frame = tk.Frame(root, bg="#1e1e1e", pady=6)
    nav_frame.pack(fill=tk.X, padx=8)

    btn_style = {
        "bg": "#3c3c3c",
        "fg": "#cccccc",
        "relief": tk.FLAT,
        "padx": 10,
        "pady": 4,
        "cursor": "hand2",
    }

    danger_btn_style = {
        "bg": "#5a2d2d",
        "fg": "#ffffff",
        "relief": tk.FLAT,
        "padx": 10,
        "pady": 4,
        "cursor": "hand2",
    }

    status_var = tk.StringVar(value="")

    def set_status(message: str) -> None:
        status_var.set(message)
        print(message)

    def has_current_image() -> bool:
        if not paths:
            set_status("No hay imágenes cargadas.")
            return False
        return True

    def current_path() -> Path:
        return paths[state["idx"]]

    name_frame = tk.Frame(nav_frame, bg="#1e1e1e")
    name_frame.pack(side=tk.LEFT, padx=8)

    nav_label = tk.Label(
        name_frame,
        text="",
        bg="#1e1e1e",
        fg="#cccccc",
        font=("monospace", 9),
    )
    nav_label.pack(side=tk.LEFT, padx=(0, 8))

    def update_nav() -> None:
        if not paths:
            nav_label.config(text="[0 / 0]  Sin imágenes")
            return

        nav_label.config(
            text=f"[{state['idx'] + 1} / {len(paths)}]  {current_path().name}"
        )

    def copy_name() -> None:
        if not has_current_image():
            return

        name = current_path().name

        root.clipboard_clear()
        root.clipboard_append(name)
        root.update()  # mantiene el contenido del portapapeles después del click

        set_status(f"Nombre copiado: {name}")

    def open_current_in_file_explorer() -> None:
        if not has_current_image():
            return

        path = current_path()

        try:
            open_path_in_file_explorer(path)
            set_status(f"Abriendo en explorador: {path}")
        except Exception as ex:
            set_status(f"No se pudo abrir el explorador: {ex}")

    def move_to_discarded() -> None:
        if not has_current_image():
            return

        old_path = current_path()

        # Carpeta [discarted] al mismo nivel de las imágenes
        discarded_dir = old_path.parent / "[discarted]"
        discarded_dir.mkdir(exist_ok=True)

        new_path = unique_destination(discarded_dir / old_path.name)

        try:
            shutil.move(str(old_path), str(new_path))
        except Exception as ex:
            set_status(f"No se pudo mover '{old_path.name}': {ex}")
            return

        # Quitar imagen de la lista actual
        paths.pop(state["idx"])

        # Si ya no quedan imágenes
        if not paths:
            state["idx"] = 0
            state["image"] = None

            update_nav()

            for lbl in (lbl_orig, lbl_mask, lbl_fill, lbl_edge):
                lbl.config(image="", text="Sin imágenes", fg="#cccccc")

            set_status(f"Movida a {discarded_dir}: {new_path.name}. No quedan imágenes.")
            return

        # Si se movió la última imagen, ajustar índice
        if state["idx"] >= len(paths):
            state["idx"] = len(paths) - 1

        state["image"] = load_image(current_path())

        update_panels()
        update_nav()

        set_status(f"Movida a {discarded_dir}: {new_path.name}")

    tk.Button(
        name_frame,
        text="📋 Copiar",
        command=copy_name,
        **btn_style,
    ).pack(side=tk.LEFT, padx=2)

    tk.Button(
        name_frame,
        text="📂 Abrir",
        command=open_current_in_file_explorer,
        **btn_style,
    ).pack(side=tk.LEFT, padx=2)

    tk.Button(
        name_frame,
        text="🗑 [discarted]",
        command=move_to_discarded,
        **danger_btn_style,
    ).pack(side=tk.LEFT, padx=2)

    # ── Frame de Carpetas ─────────────────────────────────────────────────────
    folder_frame = tk.Frame(root, bg="#2d2d2d", pady=8)
    folder_frame.pack(fill=tk.X, padx=8, pady=4)

    tk.Label(
        folder_frame,
        text="Carpetas Threshold (haz clic para mover):",
        bg="#2d2d2d",
        fg="#cccccc",
        font=("sans-serif", 9, "bold"),
    ).pack(anchor="w", padx=12)

    # Subframe para los botones de carpetas
    buttons_frame = tk.Frame(folder_frame, bg="#2d2d2d")
    buttons_frame.pack(fill=tk.X, padx=12, pady=4)

    # Carpetas por defecto
    default_folders = ["th_0", "th_10", "th_20", "th_30", "th_40", "th_50", "th_60", "th_70", "th_80", "th_90", "th_100"]
    custom_folders = []  # Lista de carpetas personalizadas

    def move_to_folder(folder_name: str) -> None:
        """Mueve la imagen actual a la carpeta especificada."""
        if not has_current_image():
            set_status("No hay imagen cargada")
            return

        old_path = current_path()
        target_dir = old_path.parent / folder_name

        # Crear la carpeta si no existe
        try:
            target_dir.mkdir(exist_ok=True)
        except Exception as ex:
            set_status(f"No se pudo crear '{folder_name}': {ex}")
            return

        new_path = unique_destination(target_dir / old_path.name)

        try:
            shutil.move(str(old_path), str(new_path))
        except Exception as ex:
            set_status(f"No se pudo mover '{old_path.name}' a '{folder_name}': {ex}")
            return

        # Quitar imagen de la lista actual
        paths.pop(state["idx"])

        # Si ya no quedan imágenes
        if not paths:
            state["idx"] = 0
            state["image"] = None

            update_nav()

            for lbl in (lbl_orig, lbl_mask, lbl_fill, lbl_edge):
                lbl.config(image="", text="Sin imágenes", fg="#cccccc")

            set_status(f"Movida a {folder_name}: {new_path.name}. No quedan imágenes.")
            return

        # Si se movió la última imagen, ajustar índice
        if state["idx"] >= len(paths):
            state["idx"] = len(paths) - 1

        state["image"] = load_image(current_path())

        update_panels()
        update_nav()

        set_status(f"Movida a {folder_name}: {new_path.name}")

    # Crear botones para las carpetas por defecto
    for folder in default_folders:
        tk.Button(
            buttons_frame,
            text=folder,
            command=lambda f=folder: move_to_folder(f),
            bg="#3c4a3c",  # Verde oscuro
            fg="#cccccc",
            relief=tk.FLAT,
            padx=8,
            pady=2,
            cursor="hand2",
            font=("sans-serif", 8),
        ).pack(side=tk.LEFT, padx=2)

    # Frame para agregar carpetas custom
    custom_frame = tk.Frame(folder_frame, bg="#2d2d2d")
    custom_frame.pack(fill=tk.X, padx=12, pady=4)

    tk.Label(
        custom_frame,
        text="Agregar custom:",
        bg="#2d2d2d",
        fg="#aaaaaa",
        font=("sans-serif", 8),
    ).pack(side=tk.LEFT)

    custom_entry = tk.Entry(
        custom_frame,
        width=12,
        bg="#3c3c3c",
        fg="#cccccc",
        insertbackground="#cccccc",
        relief=tk.FLAT,
    )
    custom_entry.pack(side=tk.LEFT, padx=6)

    custom_buttons_frame = tk.Frame(folder_frame, bg="#2d2d2d")
    custom_buttons_frame.pack(fill=tk.X, padx=12, pady=2)

    def add_custom_folder() -> None:
        """Agregar una carpeta custom."""
        name = custom_entry.get().strip()
        if not name:
            set_status("Ingresa un nombre de carpeta")
            return
        if name in default_folders or name in custom_folders:
            set_status(f"'{name}' ya existe")
            return

        custom_folders.append(name)
        custom_entry.delete(0, tk.END)

        # Crear botón para la nueva carpeta custom
        tk.Button(
            custom_buttons_frame,
            text=name,
            command=lambda f=name: move_to_folder(f),
            bg="#4a3c3c",  # Rojo oscuro
            fg="#cccccc",
            relief=tk.FLAT,
            padx=8,
            pady=2,
            cursor="hand2",
            font=("sans-serif", 8),
        ).pack(side=tk.LEFT, padx=2)

        set_status(f"Carpeta personalizada agregada: {name}")

    tk.Button(
        custom_frame,
        text="+ Agregar",
        command=add_custom_folder,
        bg="#3c3c3c",
        fg="#cccccc",
        relief=tk.FLAT,
        padx=8,
        pady=2,
        cursor="hand2",
    ).pack(side=tk.LEFT, padx=2)

    def create_folders() -> None:
        """Crear todas las carpetas por defecto en la ubicación de la imagen actual."""
        if not has_current_image():
            set_status("No hay imagen cargada")
            return

        base_dir = current_path().parent

        created = []
        errors = []

        for folder_name in default_folders + custom_folders:
            folder_path = base_dir / folder_name
            try:
                folder_path.mkdir(exist_ok=True)
                created.append(folder_name)
            except Exception as ex:
                errors.append(f"{folder_name}: {ex}")

        if created:
            msg = f"Carpetas creadas: {', '.join(created)}"
            if errors:
                msg += f" | Errores: {'; '.join(errors)}"
            set_status(msg)
        elif errors:
            set_status(f"Errores: {'; '.join(errors)}")
        else:
            set_status("No hay carpetas para crear")

    tk.Button(
        folder_frame,
        text="📁 Crear Todas las Carpetas",
        command=create_folders,
        bg="#2d5a2d",
        fg="#ffffff",
        relief=tk.FLAT,
        padx=12,
        pady=4,
        cursor="hand2",
    ).pack(anchor="w", padx=12, pady=(0, 4))

    def go(delta: int) -> None:
        if not has_current_image() or len(paths) <= 1:
            return

        state["idx"] = (state["idx"] + delta) % len(paths)
        state["image"] = load_image(current_path())

        update_panels()
        update_nav()

        set_status(f"Imagen [{state['idx'] + 1}/{len(paths)}]: {current_path().name}")

    if len(paths) > 1:
        tk.Button(
            nav_frame,
            text="◀  Anterior",
            command=lambda: go(-1),
            **btn_style,
        ).pack(side=tk.LEFT, padx=4)

        tk.Button(
            nav_frame,
            text="Siguiente  ▶",
            command=lambda: go(+1),
            **btn_style,
        ).pack(side=tk.LEFT, padx=4)

    status_label = tk.Label(
        nav_frame,
        textvariable=status_var,
        bg="#1e1e1e",
        fg="#aaaaaa",
        font=("sans-serif", 9),
    )
    status_label.pack(side=tk.LEFT, padx=8)

    def save() -> None:
        if not has_current_image():
            return

        path = current_path()
        out = path.parent / (path.stem + "_contorno.png")

        _, _, edge = run_pipeline(
            state["image"],
            blur_var.get(),
            thresh_var.get(),
        )

        Image.fromarray(edge).save(out)

        set_status(f"Guardado: {out}")

    tk.Button(
        nav_frame,
        text="💾 Guardar (S)",
        command=save,
        **btn_style,
    ).pack(side=tk.RIGHT, padx=4)

    # ── Teclado ───────────────────────────────────────────────────────────────
    def on_key(event: tk.Event) -> None:
        k = event.keysym.lower()

        if k in ("q", "escape"):
            on_close()
        elif k == "s":
            save()
        elif k == "c":
            copy_name()
        elif k == "o":
            open_current_in_file_explorer()
        elif k == "delete":
            move_to_discarded()
        elif k in ("left", "a") and len(paths) > 1:
            go(-1)
        elif k in ("right", "d") and len(paths) > 1:
            go(+1)

    root.bind("<Key>", on_key)

    def on_close() -> None:
        b = blur_var.get()
        t = thresh_var.get()

        print(f"\n── Parámetros finales ── copia a img_border.py ──")
        print(f"  BLUR_RADIUS  = {b}")
        print(f"  THRESHOLD    = {t}")
        print(f"─────────────────────────────────────────────────")

        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    # ── Arranque ──────────────────────────────────────────────────────────────
    update_nav()
    update_panels()
    root.mainloop()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    target = Path(sys.argv[1])

    if target.is_file():
        paths = [target]

    elif target.is_dir():
        paths = sorted(
            f for f in target.glob("*")
            if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
        )

        if not paths:
            print(f"No se encontraron imágenes en '{target}'.")
            sys.exit(1)

    else:
        print(f"Error: '{target}' no es un archivo ni carpeta válida.")
        sys.exit(1)

    run_gui(paths)
