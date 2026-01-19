import datetime
import locale
import os
import sys
import tkinter as tk
from pathlib import Path
from urllib.parse import urlparse
from configparser import ConfigParser
from tkinter import filedialog, messagebox, ttk

import qrcode
from PIL import Image, ImageTk


APP_TITLE = "QR Generator"
DEFAULT_QR_BOX_SIZE = 10
DEFAULT_QR_BORDER = 4
LOGO_FILENAME = "Logo pausa.jpeg"


STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "QR Generator",
        "title": "QR Generator",
        "code_label": "Content:",
        "type_label": "Type:",
        "type_number": "Number",
        "type_url": "URL / Website",
        "type_phone": "Phone",
        "type_whatsapp": "WhatsApp",
        "type_image": "Image",
        "type_text": "Text",
        "image_tools": "Image",
        "image_choose": "Choose image…",
        "image_hint": "Tip: for phones, use a public image URL (http/https). Local file paths only work on this PC.",
        "generate": "Generate QR",
        "save": "Save PNG…",
        "status_prompt": "Enter content and press Enter.",
        "preview": "Preview",
        "tip": "Tip: paste the content and press Enter. The field stays selected.",
        "warn_enter": "Enter content.",
        "warn_invalid_number": "Enter digits only.",
        "warn_invalid_url": "Enter a valid URL (example: https://example.com).",
        "warn_invalid_phone": "Enter a phone number (digits, optional +).",
        "warn_invalid_whatsapp": "Enter a WhatsApp number (digits, optional +).",
        "warn_invalid_image": "Choose an image file or enter a valid image URL (http/https).",
        "err_generate": "Could not generate the QR.\n\nDetails: {error}",
        "save_title": "Save QR as PNG",
        "err_save": "Could not save the file.\n\nDetails: {error}",
        "status_generated": "QR generated for: {code}",
        "status_saved": "Saved: {path}",
        "footer_group": "Footer image",
        "footer_enabled": "Add footer image",
        "footer_choose": "Choose…",
        "footer_default": "Default",
        "footer_remove": "Remove",
        "footer_label_default": "(Default footer image)",
        "footer_label_disabled": "(Disabled)",
        "footer_label_none": "(No footer image)",
        "footer_label_selected": "Image: {name}",
        "status_footer_selected": "Footer image selected. Generate to preview.",
        "status_footer_default": "Using default footer image.",
        "status_footer_none": "No footer image.",
        "pick_footer_title": "Choose footer image",
        "lang_menu": "Language",
        "lang_en": "English",
        "lang_es": "Spanish",
    },
    "es": {
        "app_title": "Generador de QR",
        "title": "Generador de QR",
        "code_label": "Contenido:",
        "type_label": "Tipo:",
        "type_number": "Número",
        "type_url": "URL / Web",
        "type_phone": "Teléfono",
        "type_whatsapp": "WhatsApp",
        "type_image": "Imagen",
        "type_text": "Texto",
        "image_tools": "Imagen",
        "image_choose": "Elegir imagen…",
        "image_hint": "Tip: para celulares, usá una URL pública de la imagen (http/https). Archivos locales solo funcionan en esta PC.",
        "generate": "Generar QR",
        "save": "Guardar PNG…",
        "status_prompt": "Ingresá el contenido y presioná Enter.",
        "preview": "Vista previa",
        "tip": "Tip: pegá el contenido y tocá Enter. El campo queda seleccionado para el próximo.",
        "warn_enter": "Ingresá un contenido.",
        "warn_invalid_number": "Ingresá solo dígitos.",
        "warn_invalid_url": "Ingresá una URL válida (ejemplo: https://ejemplo.com).",
        "warn_invalid_phone": "Ingresá un teléfono (dígitos, opcional +).",
        "warn_invalid_whatsapp": "Ingresá un número de WhatsApp (dígitos, opcional +).",
        "warn_invalid_image": "Elegí un archivo de imagen o ingresá una URL válida (http/https).",
        "err_generate": "No se pudo generar el QR.\n\nDetalle: {error}",
        "save_title": "Guardar QR como PNG",
        "err_save": "No se pudo guardar el archivo.\n\nDetalle: {error}",
        "status_generated": "QR generado para: {code}",
        "status_saved": "Guardado: {path}",
        "footer_group": "Imagen de pie",
        "footer_enabled": "Agregar imagen de pie",
        "footer_choose": "Elegir…",
        "footer_default": "Por defecto",
        "footer_remove": "Quitar",
        "footer_label_default": "(Imagen de pie por defecto)",
        "footer_label_disabled": "(Desactivado)",
        "footer_label_none": "(Sin imagen de pie)",
        "footer_label_selected": "Imagen: {name}",
        "status_footer_selected": "Imagen de pie seleccionada. Generá el QR para ver el resultado.",
        "status_footer_default": "Usando imagen de pie por defecto.",
        "status_footer_none": "Sin imagen de pie.",
        "pick_footer_title": "Elegir imagen de pie",
        "lang_menu": "Idioma",
        "lang_en": "Inglés",
        "lang_es": "Español",
    },
}


CONTENT_TYPE_KEYS: tuple[str, ...] = ("number", "url", "phone", "whatsapp", "image", "text")


def _path_to_file_uri(path: str) -> str:
    return Path(path).resolve().as_uri()


def _is_http_url(value: str) -> bool:
    try:
        parsed = urlparse(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except Exception:
        return False


def _sanitize_filename_fragment(value: str, max_len: int = 40) -> str:
    safe = []
    for ch in value.strip():
        if ch.isalnum():
            safe.append(ch)
        elif ch in {" ", "_", "-"}:
            safe.append("_")
        # descartar el resto (:/\\?* etc.)
    out = "".join(safe).strip("_")
    if not out:
        return "QR"
    return out[:max_len]


def _normalize_phone_digits(raw: str) -> str:
    s = raw.strip()
    keep_plus = s.startswith("+")
    digits = "".join(ch for ch in s if ch.isdigit())
    if keep_plus and digits:
        return "+" + digits
    return digits


def build_qr_payload(raw: str, content_type: str) -> tuple[str | None, str]:
    """Devuelve (payload, warning_key).

    Si payload es None, warning_key indica qué mensaje mostrar.
    """
    value = (raw or "").strip()
    if not value:
        return None, "warn_enter"

    if content_type == "number":
        if not value.isdigit():
            return None, "warn_invalid_number"
        return value, ""

    if content_type == "url":
        # Aceptar URLs sin esquema y agregar https://
        v = value
        if not (v.lower().startswith("http://") or v.lower().startswith("https://")):
            v = "https://" + v
        # Validación mínima
        if "." not in v.split("//", 1)[-1]:
            return None, "warn_invalid_url"
        return v, ""

    if content_type == "phone":
        phone = _normalize_phone_digits(value)
        if len(phone.lstrip("+")) < 6:
            return None, "warn_invalid_phone"
        return f"tel:{phone}", ""

    if content_type == "whatsapp":
        # Preferir formato wa.me (requiere solo dígitos sin '+')
        phone = _normalize_phone_digits(value).lstrip("+")
        if len(phone) < 6:
            return None, "warn_invalid_whatsapp"
        return f"https://wa.me/{phone}", ""

    if content_type == "image":
        # Para que "muestre" la imagen al escanear, el QR debe contener un link.
        # - Recomendado: URL pública (http/https) a la imagen.
        # - Alternativa: file://... (solo funciona en esta PC).
        v = value

        if v.lower().startswith("data:image/"):
            # Algunos lectores aceptan data URI, pero no es universal.
            return v, ""

        if v.lower().startswith("file://"):
            return v, ""

        if os.path.exists(v):
            try:
                return _path_to_file_uri(v), ""
            except Exception:
                return None, "warn_invalid_image"

        if not (v.lower().startswith("http://") or v.lower().startswith("https://")):
            v = "https://" + v
        if not _is_http_url(v):
            return None, "warn_invalid_image"
        return v, ""

    # text
    return value, ""


def resource_path(relative_path: str) -> str:
    """Devuelve el path a un recurso tanto en dev como empaquetado con PyInstaller."""
    base_path = getattr(sys, "_MEIPASS", None)
    if base_path:
        return os.path.join(base_path, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)


def app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def user_config_path() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "QR-Generador", "settings.ini")


def _normalize_lang(value: str | None) -> str:
    if not value:
        return ""
    v = value.strip().lower()
    if v in {"en", "english", "eng", "en-us", "en_us"}:
        return "en"
    if v in {"es", "spanish", "spa", "es-ar", "es_ar", "es-es", "es_es"}:
        return "es"
    if v.startswith("en") or "english" in v:
        return "en"
    if v.startswith("es") or "spanish" in v or "espa" in v:
        return "es"
    return ""


def detect_default_language() -> str:
    # Preferir locale del sistema
    loc = ""
    try:
        loc = locale.getlocale()[0] or ""
    except Exception:
        loc = ""

    norm = _normalize_lang(loc)
    if norm:
        return norm

    env_lang = os.environ.get("LANG", "")
    norm = _normalize_lang(env_lang)
    if norm:
        return norm

    return "es"


def load_language_preference() -> str:
    """Orden de prioridad: user config -> app config (escrito por instalador) -> idioma del sistema."""
    # User config
    for path in (user_config_path(), os.path.join(app_dir(), "qrgen.ini")):
        try:
            if not os.path.exists(path):
                continue
            parser = ConfigParser()
            parser.read(path, encoding="utf-8")
            lang = ""
            if parser.has_option("app", "language"):
                lang = parser.get("app", "language")
            norm = _normalize_lang(lang)
            if norm:
                return norm
        except Exception:
            continue

    return detect_default_language()


def save_user_language_preference(lang: str) -> None:
    lang_norm = _normalize_lang(lang) or lang
    path = user_config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    parser = ConfigParser()
    if os.path.exists(path):
        try:
            parser.read(path, encoding="utf-8")
        except Exception:
            parser = ConfigParser()
    if not parser.has_section("app"):
        parser.add_section("app")
    parser.set("app", "language", lang_norm)
    with open(path, "w", encoding="utf-8") as f:
        parser.write(f)


def _now_stamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def make_qr_image(data: str) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=DEFAULT_QR_BOX_SIZE,
        border=DEFAULT_QR_BORDER,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    if hasattr(img, "convert"):
        img = img.convert("RGB")
    return img


def make_branded_qr_image(data: str, logo_path: str | None = None) -> Image.Image:
    """Genera QR con el logo debajo (similar al ejemplo).

    - Si logo_path es None: usa el logo por defecto del proyecto (LOGO_FILENAME).
    - Si logo_path es "": no agrega logo (devuelve solo el QR).
    - Si logo_path es una ruta: usa ese archivo.
    """
    qr_img = make_qr_image(data)

    if logo_path == "":
        return qr_img

    if logo_path is None:
        logo_path = resource_path(LOGO_FILENAME)
    if not os.path.exists(logo_path):
        return qr_img

    logo = Image.open(logo_path)
    if getattr(logo, "mode", None) not in ("RGB", "RGBA"):
        logo = logo.convert("RGBA")

    # Normalizar fondo del QR
    if qr_img.mode != "RGB":
        qr_img = qr_img.convert("RGB")

    # Escalar logo para que quede prolijo debajo del QR
    qr_w, qr_h = qr_img.size
    max_logo_w = int(qr_w * 0.85)
    max_logo_h = int(qr_h * 0.30)
    logo.thumbnail((max_logo_w, max_logo_h), Image.Resampling.LANCZOS)

    pad = max(16, qr_w // 25)
    bg = Image.new("RGB", (qr_w + pad * 2, qr_h + logo.size[1] + pad * 3), "white")

    # Pegar QR centrado
    qr_x = (bg.size[0] - qr_w) // 2
    bg.paste(qr_img, (qr_x, pad))

    # Pegar logo centrado, preservando transparencia si existe
    logo_x = (bg.size[0] - logo.size[0]) // 2
    logo_y = pad * 2 + qr_h
    if logo.mode == "RGBA":
        bg.paste(logo, (logo_x, logo_y), mask=logo.split()[-1])
    else:
        bg.paste(logo.convert("RGB"), (logo_x, logo_y))

    return bg


class QrGenApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.lang = load_language_preference() or "es"
        self.root.title(self.tr("app_title"))
        self.root.minsize(520, 520)

        self._last_pil_image: Image.Image | None = None
        self._last_tk_image: ImageTk.PhotoImage | None = None
        self._last_save_stub: str = "QR"
        self._last_status_value: str = ""

        self.code_var = tk.StringVar()
        self.content_type_key_var = tk.StringVar(value="number")
        self.content_type_display_var = tk.StringVar()

        self.use_logo_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value=self.tr("status_prompt"))

        self._logo_custom_path: str | None = None
        self.logo_label_var = tk.StringVar(value=self.tr("footer_label_disabled"))

        self._image_hint_var = tk.StringVar(value=self.tr("image_hint"))

        self._build_menu()

        container = tk.Frame(root, padx=14, pady=14)
        container.pack(fill="both", expand=True)

        self.title_label = tk.Label(container, text=self.tr("title"), font=("Segoe UI", 16, "bold"))
        self.title_label.pack(anchor="w")

        form = tk.Frame(container)
        form.pack(fill="x", pady=(12, 10))

        self.code_label = tk.Label(form, text=self.tr("code_label"))
        self.code_label.grid(row=0, column=0, sticky="w")

        self.type_label = tk.Label(form, text=self.tr("type_label"))
        self.type_label.grid(row=0, column=1, sticky="w", padx=(10, 0))

        self.type_combo = ttk.Combobox(
            form,
            textvariable=self.content_type_display_var,
            state="readonly",
            width=18,
        )
        self.type_combo.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(4, 0))
        self.type_combo.bind("<<ComboboxSelected>>", self._on_type_changed)
        self._refresh_type_options()

        self.entry = tk.Entry(form, textvariable=self.code_var, width=34)
        self.entry.grid(row=1, column=0, sticky="we", pady=(4, 0))

        self.btn_generate = tk.Button(form, text=self.tr("generate"), command=self.generate)
        self.btn_generate.grid(row=1, column=2, padx=(10, 0), pady=(4, 0))

        self.btn_save = tk.Button(form, text=self.tr("save"), command=self.save_png, state="disabled")
        self.btn_save.grid(row=1, column=3, padx=(10, 0), pady=(4, 0))

        # Herramientas para tipo Imagen (solo se muestran cuando corresponde)
        self.image_row = tk.Frame(form)
        self.image_row.grid(row=2, column=0, columnspan=4, sticky="we", pady=(10, 0))

        self.image_tools_label = tk.Label(self.image_row, text=self.tr("image_tools"))
        self.image_tools_label.grid(row=0, column=0, sticky="w")

        self.btn_choose_image = tk.Button(self.image_row, text=self.tr("image_choose"), command=self.choose_image)
        self.btn_choose_image.grid(row=0, column=1, sticky="w", padx=(10, 0))

        self.image_hint_label = tk.Label(self.image_row, textvariable=self._image_hint_var, fg="#666")
        self.image_hint_label.grid(row=0, column=2, sticky="w", padx=(10, 0))
        self.image_row.grid_columnconfigure(2, weight=1)

        self.image_row.grid_remove()

        logo_row = tk.Frame(form)
        logo_row.grid(row=3, column=0, columnspan=4, sticky="we", pady=(10, 0))

        self.chk_use_logo = tk.Checkbutton(
            logo_row,
            text=self.tr("footer_enabled"),
            variable=self.use_logo_var,
            command=self._on_logo_toggle,
        )
        self.chk_use_logo.grid(row=0, column=0, sticky="w")

        tk.Label(logo_row, textvariable=self.logo_label_var, fg="#555").grid(row=0, column=1, sticky="w", padx=(10, 0))

        self.btn_choose_logo = tk.Button(logo_row, text=self.tr("footer_choose"), command=self.choose_logo)
        self.btn_choose_logo.grid(row=0, column=2, padx=(10, 0))

        self.btn_default_logo = tk.Button(logo_row, text=self.tr("footer_default"), command=self.use_default_logo)
        self.btn_default_logo.grid(row=0, column=3, padx=(8, 0))

        self.btn_clear_logo = tk.Button(logo_row, text=self.tr("footer_remove"), command=self.clear_logo)
        self.btn_clear_logo.grid(row=0, column=4, padx=(8, 0))

        logo_row.grid_columnconfigure(1, weight=1)

        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=0)
        form.grid_columnconfigure(2, weight=0)
        form.grid_columnconfigure(3, weight=0)

        self.lbl_status = tk.Label(container, textvariable=self.status_var, fg="#333")
        self.lbl_status.pack(anchor="w", pady=(0, 10))

        self.preview_frame = tk.LabelFrame(container, text=self.tr("preview"))
        self.preview_frame.pack(fill="both", expand=True)

        self.preview = tk.Label(self.preview_frame, bg="white", relief="solid", borderwidth=1)
        self.preview.pack(fill="both", expand=True, padx=10, pady=10)

        self.hint_label = tk.Label(container, text=self.tr("tip"), fg="#666")
        self.hint_label.pack(anchor="w", pady=(10, 0))

        self.entry.bind("<Return>", lambda _e: self.generate())
        self.root.bind("<Escape>", lambda _e: self.root.quit())

        self.entry.focus_set()
        self.entry.selection_range(0, tk.END)

        self._on_logo_toggle()
        self._apply_type_ui()

    def _refresh_type_options(self) -> None:
        values = [
            self.tr("type_number"),
            self.tr("type_url"),
            self.tr("type_phone"),
            self.tr("type_whatsapp"),
            self.tr("type_image"),
            self.tr("type_text"),
        ]
        self.type_combo["values"] = values

        key = self.content_type_key_var.get() or "number"
        if key not in CONTENT_TYPE_KEYS:
            key = "number"
            self.content_type_key_var.set(key)

        label = {
            "number": self.tr("type_number"),
            "url": self.tr("type_url"),
            "phone": self.tr("type_phone"),
            "whatsapp": self.tr("type_whatsapp"),
            "image": self.tr("type_image"),
            "text": self.tr("type_text"),
        }[key]
        self.content_type_display_var.set(label)

    def _on_type_changed(self, _event: object | None = None) -> None:
        v = self.content_type_display_var.get()
        mapping = {
            self.tr("type_number"): "number",
            self.tr("type_url"): "url",
            self.tr("type_phone"): "phone",
            self.tr("type_whatsapp"): "whatsapp",
            self.tr("type_image"): "image",
            self.tr("type_text"): "text",
        }
        self.content_type_key_var.set(mapping.get(v, "number"))
        self._apply_type_ui()

    def _apply_type_ui(self) -> None:
        if (self.content_type_key_var.get() or "number") == "image":
            self.image_row.grid()
        else:
            self.image_row.grid_remove()

    def tr(self, key: str, **kwargs: object) -> str:
        table = STRINGS.get(self.lang) or STRINGS["es"]
        template = table.get(key) or STRINGS["es"].get(key) or key
        try:
            return template.format(**kwargs)
        except Exception:
            return template

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root)
        lang_menu = tk.Menu(menubar, tearoff=0)
        lang_menu.add_command(label=STRINGS["en"]["lang_en"], command=lambda: self.set_language("en"))
        lang_menu.add_command(label=STRINGS["es"]["lang_es"], command=lambda: self.set_language("es"))
        menubar.add_cascade(label=self.tr("lang_menu"), menu=lang_menu)
        self.root.config(menu=menubar)
        self._menubar = menubar
        self._lang_menu = lang_menu

    def set_language(self, lang: str) -> None:
        norm = _normalize_lang(lang) or lang
        if norm not in ("en", "es"):
            return
        if self.lang == norm:
            return
        self.lang = norm
        save_user_language_preference(self.lang)
        self.apply_language()

    def apply_language(self) -> None:
        self.root.title(self.tr("app_title"))
        self.title_label.configure(text=self.tr("title"))
        self.code_label.configure(text=self.tr("code_label"))
        self.type_label.configure(text=self.tr("type_label"))
        self.btn_generate.configure(text=self.tr("generate"))
        self.btn_save.configure(text=self.tr("save"))
        self.preview_frame.configure(text=self.tr("preview"))
        self.hint_label.configure(text=self.tr("tip"))

        self.image_tools_label.configure(text=self.tr("image_tools"))
        self.btn_choose_image.configure(text=self.tr("image_choose"))
        self._image_hint_var.set(self.tr("image_hint"))

        self.chk_use_logo.configure(text=self.tr("footer_enabled"))
        self.btn_choose_logo.configure(text=self.tr("footer_choose"))
        self.btn_default_logo.configure(text=self.tr("footer_default"))
        self.btn_clear_logo.configure(text=self.tr("footer_remove"))

        # Actualizar etiqueta de footer según estado actual
        if not self.use_logo_var.get():
            self.logo_label_var.set(self.tr("footer_label_disabled"))
        else:
            if self._logo_custom_path is None:
                self.logo_label_var.set(self.tr("footer_label_default"))
            elif self._logo_custom_path == "":
                self.logo_label_var.set(self.tr("footer_label_none"))
            else:
                self.logo_label_var.set(self.tr("footer_label_selected", name=os.path.basename(self._logo_custom_path)))

        # Menú
        self._menubar.entryconfigure(1, label=self.tr("lang_menu"))
        self._refresh_type_options()
        self._apply_type_ui()

    def choose_image(self) -> None:
        path = filedialog.askopenfilename(
            title=self.tr("image_choose"),
            filetypes=[
                ("Imágenes", "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.webp"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not path:
            return

        try:
            uri = _path_to_file_uri(path)
        except Exception:
            uri = path

        self.code_var.set(uri)
        self.entry.focus_set()
        self.entry.selection_range(0, tk.END)

    def _on_logo_toggle(self) -> None:
        enabled = bool(self.use_logo_var.get())
        state = "normal" if enabled else "disabled"
        self.btn_choose_logo.configure(state=state)
        self.btn_default_logo.configure(state=state)
        self.btn_clear_logo.configure(state=state)

        if not enabled:
            self.logo_label_var.set(self.tr("footer_label_disabled"))
        else:
            if self._logo_custom_path is None:
                self.logo_label_var.set(self.tr("footer_label_default"))
            elif self._logo_custom_path == "":
                self.logo_label_var.set(self.tr("footer_label_none"))
            else:
                self.logo_label_var.set(self.tr("footer_label_selected", name=os.path.basename(self._logo_custom_path)))

    def choose_logo(self) -> None:
        path = filedialog.askopenfilename(
            title=self.tr("pick_footer_title"),
            filetypes=[
                ("Imágenes", "*.png;*.jpg;*.jpeg;*.bmp;*.gif"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not path:
            return

        if not self.use_logo_var.get():
            self.use_logo_var.set(True)
            self._on_logo_toggle()

        self._logo_custom_path = path
        self.logo_label_var.set(self.tr("footer_label_selected", name=os.path.basename(path)))
        self.status_var.set(self.tr("status_footer_selected"))

    def use_default_logo(self) -> None:
        if not self.use_logo_var.get():
            self.use_logo_var.set(True)
            self._on_logo_toggle()
        self._logo_custom_path = None
        self.logo_label_var.set(self.tr("footer_label_default"))
        self.status_var.set(self.tr("status_footer_default"))

    def clear_logo(self) -> None:
        if not self.use_logo_var.get():
            self.use_logo_var.set(True)
            self._on_logo_toggle()
        self._logo_custom_path = ""
        self.logo_label_var.set(self.tr("footer_label_none"))
        self.status_var.set(self.tr("status_footer_none"))

    def generate(self) -> None:
        raw = self.code_var.get().strip()
        content_type = self.content_type_key_var.get() or "number"

        payload, warn_key = build_qr_payload(raw, content_type)
        if payload is None:
            messagebox.showwarning(self.tr("app_title"), self.tr(warn_key or "warn_enter"))
            self.entry.focus_set()
            return

        try:
            if not self.use_logo_var.get():
                pil_img = make_qr_image(payload)
            else:
                pil_img = make_branded_qr_image(payload, self._logo_custom_path)
        except Exception as ex:
            messagebox.showerror(self.tr("app_title"), self.tr("err_generate", error=str(ex)))
            return

        max_size = 420
        preview_img = pil_img.copy()
        preview_img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

        self._last_pil_image = pil_img
        self._last_tk_image = ImageTk.PhotoImage(preview_img)
        self.preview.configure(image=self._last_tk_image)

        self._last_status_value = raw
        self._last_save_stub = _sanitize_filename_fragment(raw)
        self.status_var.set(self.tr("status_generated", code=raw))
        self.btn_save.configure(state="normal")

        self.entry.focus_set()
        self.entry.selection_range(0, tk.END)

    def save_png(self) -> None:
        if self._last_pil_image is None:
            return

        stub = self._last_save_stub or "QR"
        default_name = f"QR_{stub}_{_now_stamp()}.png"

        path = filedialog.asksaveasfilename(
            title=self.tr("save_title"),
            defaultextension=".png",
            initialfile=default_name,
            filetypes=[("PNG", "*.png")],
        )
        if not path:
            return

        try:
            self._last_pil_image.save(path, format="PNG")
        except Exception as ex:
            messagebox.showerror(self.tr("app_title"), self.tr("err_save", error=str(ex)))
            return

        self.status_var.set(self.tr("status_saved", path=path))


def main() -> None:
    root = tk.Tk()
    QrGenApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
