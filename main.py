from datetime import datetime
import json
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
import unicodedata


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data.json"
FALLBACK_DATA_FILE = BASE_DIR / "data_2.json"

DAYS_ORDER = ["lunes", "martes", "miercoles", "jueves", "viernes"]
DAY_LABELS = {
    "lunes": "Lunes",
    "martes": "Martes",
    "miercoles": "Miércoles",
    "jueves": "Jueves",
    "viernes": "Viernes",
}

SUBJECT_LABELS = {
    "fisica_quimica": "Física y Química",
    "fisica_quimica_lab": "FyQ Laboratorio",
    "catalan": "Catalán",
    "catalan_lectura": "Catalán Lectura",
    "castellano": "Castellano",
    "castellano_lectura": "Castellano Lectura",
    "mates": "Matemáticas",
    "lectura": "Lectura",
    "sociales": "Sociales",
    "educacion_fisica": "Educación Física",
    "musica": "Música",
    "tecnologia": "Tecnología",
    "tecnologia_taller": "Tecnología Taller",
    "optativa": "Optativa",
    "comunicacion": "Comunicación",
    "tutoria": "Tutoría",
    "ingles": "Inglés",
}


def normalize_key(text: str) -> str:
    cleaned = unicodedata.normalize("NFKD", str(text).strip().lower())
    without_accents = "".join(ch for ch in cleaned if not unicodedata.combining(ch))
    for ch in (" ", "-", "/"):
        without_accents = without_accents.replace(ch, "_")
    while "__" in without_accents:
        without_accents = without_accents.replace("__", "_")
    return without_accents.strip("_")


def format_subject(slug: str) -> str:
    norm = normalize_key(slug)
    if norm in SUBJECT_LABELS:
        return SUBJECT_LABELS[norm]
    return str(slug).replace("_", " ").strip().capitalize()


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = str(hex_color).strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    if len(cleaned) != 6:
        return (92, 107, 192)
    try:
        return tuple(int(cleaned[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return (92, 107, 192)


def contrasting_text_color(hex_color: str) -> str:
    r, g, b = hex_to_rgb(hex_color)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return "#14181F" if luminance > 0.62 else "#FFFFFF"


def tint_hex(hex_color: str, factor: float = 0.88) -> str:
    r, g, b = hex_to_rgb(hex_color)
    nr = int(r + (255 - r) * factor)
    ng = int(g + (255 - g) * factor)
    nb = int(b + (255 - b) * factor)
    return f"#{nr:02x}{ng:02x}{nb:02x}"


def _extract_subject_names(value) -> list[str]:
    result: list[str] = []
    if isinstance(value, str):
        val = normalize_key(value)
        if val:
            result.append(val)
    elif isinstance(value, list):
        for item in value:
            result.extend(_extract_subject_names(item))
    elif isinstance(value, dict):
        for key in ("asignatura", "subject", "materia", "nombre", "name", "id", "slug"):
            if key in value and value[key]:
                result.extend(_extract_subject_names(value[key]))
                break
    return result


def _extract_material_items(value) -> list[str]:
    items: list[str] = []
    if isinstance(value, list):
        for entry in value:
            if isinstance(entry, str) and entry.strip():
                items.append(entry.strip())
            elif isinstance(entry, dict):
                for key in ("nombre", "name", "item", "objeto", "material", "titulo", "title"):
                    if key in entry and entry[key]:
                        items.append(str(entry[key]).strip())
                        break
    elif isinstance(value, str) and value.strip():
        items.append(value.strip())
    elif isinstance(value, dict):
        for key in ("items", "objetos", "material", "lista"):
            if key in value:
                items.extend(_extract_material_items(value[key]))
    return items


class IBagSchoolApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("iBag — Mochila Escolar")
        self.root.geometry("940x640")
        self.root.minsize(760, 540)

        self.bg_app = "#F3F5F9"
        self.bg_card = "#FFFFFF"
        self.bg_subtle = "#EEF1F6"
        self.text_main = "#18202C"
        self.text_muted = "#64748B"
        self.border_color = "#DCE3EC"

        self.root.configure(bg=self.bg_app)
        self.source_info = ""
        self.data = self.load_data()
        self.current_day = self._initial_day()
        self.selected_subject: str | None = None
        self.check_vars: dict[tuple[str, str], tk.BooleanVar] = {}

        self._configure_styles()
        self._build_layout()
        self.select_day(self.current_day)

    def _initial_day(self) -> str:
        idx = datetime.now().weekday()
        if 0 <= idx < len(DAYS_ORDER):
            return DAYS_ORDER[idx]
        return "lunes"

    def _configure_styles(self):
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("App.TFrame", background=self.bg_app)
        style.configure("Card.TFrame", background=self.bg_card)
        style.configure(
            "Title.TLabel",
            background=self.bg_app,
            foreground=self.text_main,
            font=("Segoe UI", 18, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=self.bg_app,
            foreground=self.text_muted,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Source.TLabel",
            background=self.bg_app,
            foreground="#475569",
            font=("Segoe UI", 9),
        )
        style.configure(
            "CardTitle.TLabel",
            background=self.bg_card,
            foreground=self.text_main,
            font=("Segoe UI", 13, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background=self.bg_card,
            foreground=self.text_muted,
            font=("Segoe UI", 9),
        )
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))
        style.configure("Action.TButton", font=("Segoe UI", 9), padding=(10, 5))

    def _parse_raw_data(self, raw: dict) -> dict:
        horario = {day: [] for day in DAYS_ORDER}
        raw_horario = raw.get("horario", raw.get("schedule", {}))

        if isinstance(raw_horario, dict):
            normalized_day_map = {normalize_key(k): v for k, v in raw_horario.items()}
            for day in DAYS_ORDER:
                if day in normalized_day_map:
                    horario[day] = _extract_subject_names(normalized_day_map[day])
        elif isinstance(raw_horario, list):
            # Si es una lista de 5 días o una lista plana de asignaturas
            if len(raw_horario) == len(DAYS_ORDER) and all(
                isinstance(x, (list, dict)) for x in raw_horario
            ):
                for day, entry in zip(DAYS_ORDER, raw_horario):
                    horario[day] = _extract_subject_names(entry)
            else:
                flat = _extract_subject_names(raw_horario)
                for day in DAYS_ORDER:
                    horario[day] = list(flat)

        material: dict[str, list[str]] = {}
        raw_material = raw.get("material", raw.get("materiales", raw.get("items", {})))
        if isinstance(raw_material, dict):
            for subj, items in raw_material.items():
                subj_key = normalize_key(subj)
                if subj_key:
                    material[subj_key] = _extract_material_items(items)

        colores: dict[str, str] = {}
        raw_colores = raw.get("colores", raw.get("colors", {}))
        if isinstance(raw_colores, dict):
            for k, v in raw_colores.items():
                subj_key = normalize_key(k)
                if subj_key and v:
                    colores[subj_key] = str(v).strip()

        all_subjects = set(material.keys()) | set(colores.keys())
        for day_subjects in horario.values():
            all_subjects.update(day_subjects)

        for subj in all_subjects:
            material.setdefault(subj, [])
            colores.setdefault(subj, "#5C6BC0")

        tachados: dict[str, list[str]] = {}
        raw_tachados = raw.get("tachados", raw.get("checked", {}))
        if isinstance(raw_tachados, dict):
            for day, val in raw_tachados.items():
                day_key = normalize_key(day)
                if isinstance(val, list):
                    tachados[day_key] = [str(x) for x in val]
                elif isinstance(val, dict):
                    tachados[day_key] = [str(k) for k, checked in val.items() if checked]

        return {
            "horario": horario,
            "material": material,
            "colores": colores,
            "tachados": tachados,
        }

    def load_data(self) -> dict:
        source = DATA_FILE if DATA_FILE.exists() else None
        raw = {}

        if source is not None:
            try:
                content = source.read_text(encoding="utf-8-sig").strip()
                if not content:
                    self.source_info = f"Archivo: {source.name} (vacío)"
                else:
                    loaded = json.loads(content)
                    if isinstance(loaded, dict):
                        raw = loaded
                        top_keys = ", ".join(loaded.keys()) if loaded else "ninguna"
                        self.source_info = f"Archivo: {source.name} | Claves: {top_keys}"
                    else:
                        self.source_info = f"Archivo: {source.name} (JSON no es un objeto)"
            except Exception as exc:
                self.source_info = f"Error en {source.name}: {exc}"
                messagebox.showwarning(
                    "Aviso al cargar data.json",
                    f"No se pudo leer {source.name}:\n{exc}",
                )
        else:
            self.source_info = "No existe data.json en la carpeta"

        parsed = self._parse_raw_data(raw)
        has_any_schedule = any(parsed["horario"][d] for d in DAYS_ORDER)
        has_any_material = any(parsed["material"].values())

        if not has_any_schedule and not has_any_material and FALLBACK_DATA_FILE.exists():
            try:
                fallback_loaded = json.loads(FALLBACK_DATA_FILE.read_text(encoding="utf-8-sig"))
                if isinstance(fallback_loaded, dict):
                    self.source_info += f"  ·  data.json sin datos (disponible {FALLBACK_DATA_FILE.name})"
            except Exception:
                pass

        return parsed

    def use_fallback_sample(self):
        if not FALLBACK_DATA_FILE.exists():
            messagebox.showinfo("Sin data_2.json", "No se encontró data_2.json en la carpeta.")
            return
        try:
            loaded = json.loads(FALLBACK_DATA_FILE.read_text(encoding="utf-8-sig"))
            if not isinstance(loaded, dict):
                return
            self.data = self._parse_raw_data(loaded)
            self.save_data()
            self.source_info = f"Cargado desde {FALLBACK_DATA_FILE.name} y guardado en {DATA_FILE.name}"
            self.source_lbl.configure(text=self.source_info)
            self.select_day(self.current_day)
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar {FALLBACK_DATA_FILE.name}:\n{exc}")

    def reload_from_disk(self):
        self.data = self.load_data()
        self.source_lbl.configure(text=self.source_info)
        self.select_day(self.current_day)

    def save_data(self):
        try:
            DATA_FILE.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as exc:
            messagebox.showerror(
                "Error al guardar", f"No se pudo guardar data.json:\n{exc}"
            )

    def _build_layout(self):
        outer = ttk.Frame(self.root, style="App.TFrame", padding=16)
        outer.pack(fill=tk.BOTH, expand=True)

        # Cabecera
        top_bar = ttk.Frame(outer, style="App.TFrame")
        top_bar.pack(fill=tk.X, pady=(0, 8))

        title_box = ttk.Frame(top_bar, style="App.TFrame")
        title_box.pack(side=tk.LEFT)
        ttk.Label(title_box, text="iBag", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            title_box,
            text="Prepara tu mochila según el horario y marca lo que ya llevas",
            style="Subtitle.TLabel",
        ).pack(anchor="w")

        right_top = ttk.Frame(top_bar, style="App.TFrame")
        right_top.pack(side=tk.RIGHT, anchor="center")

        self.progress_lbl = ttk.Label(
            right_top,
            text="",
            style="CardTitle.TLabel",
            background=self.bg_app,
        )
        self.progress_lbl.pack(anchor="e")

        btns_top = ttk.Frame(right_top, style="App.TFrame")
        btns_top.pack(anchor="e", pady=(4, 0))
        ttk.Button(
            btns_top, text="Recargar JSON", style="Action.TButton", command=self.reload_from_disk
        ).pack(side=tk.LEFT, padx=(0, 6))
        if FALLBACK_DATA_FILE.exists():
            ttk.Button(
                btns_top,
                text="Cargar data_2.json",
                style="Action.TButton",
                command=self.use_fallback_sample,
            ).pack(side=tk.LEFT)

        # Barra de diagnóstico del archivo
        info_bar = ttk.Frame(outer, style="App.TFrame")
        info_bar.pack(fill=tk.X, pady=(0, 10))
        self.source_lbl = ttk.Label(info_bar, text=self.source_info, style="Source.TLabel")
        self.source_lbl.pack(anchor="w")

        # Selector de días
        days_bar = tk.Frame(outer, bg=self.bg_app)
        days_bar.pack(fill=tk.X, pady=(0, 12))

        self.day_buttons: dict[str, tk.Button] = {}
        for day in DAYS_ORDER:
            btn = tk.Button(
                days_bar,
                text=DAY_LABELS[day],
                font=("Segoe UI", 10, "bold"),
                relief=tk.FLAT,
                bd=0,
                padx=16,
                pady=8,
                cursor="hand2",
                command=lambda d=day: self.select_day(d),
            )
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self.day_buttons[day] = btn

        # Contenido principal: izquierda horario del día, derecha mochila + editor de material
        content = tk.Frame(outer, bg=self.bg_app)
        content.pack(fill=tk.BOTH, expand=True)
        content.columnconfigure(0, weight=5, minsize=340)
        content.columnconfigure(1, weight=6, minsize=380)
        content.rowconfigure(0, weight=1)

        # Panel izquierdo: Horario del día
        left_card = tk.Frame(
            content,
            bg=self.bg_card,
            highlightbackground=self.border_color,
            highlightthickness=1,
            padx=14,
            pady=14,
        )
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ttk.Label(left_card, text="Horario del día", style="CardTitle.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            left_card,
            text="Pulsa una asignatura para ver o añadir su material",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        self.schedule_container = tk.Frame(left_card, bg=self.bg_card)
        self.schedule_container.pack(fill=tk.BOTH, expand=True)

        # Panel derecho: Checklist de mochila + gestión de material
        right_col = tk.Frame(content, bg=self.bg_app)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right_col.rowconfigure(0, weight=3)
        right_col.rowconfigure(1, weight=2)
        right_col.columnconfigure(0, weight=1)

        # Tarjeta superior derecha: Mochila del día (checklist)
        bag_card = tk.Frame(
            right_col,
            bg=self.bg_card,
            highlightbackground=self.border_color,
            highlightthickness=1,
            padx=14,
            pady=14,
        )
        bag_card.grid(row=0, column=0, sticky="nsew", pady=(0, 8))

        bag_header = tk.Frame(bag_card, bg=self.bg_card)
        bag_header.pack(fill=tk.X, pady=(0, 8))

        self.bag_title_lbl = ttk.Label(
            bag_header, text="Mochila", style="CardTitle.TLabel"
        )
        self.bag_title_lbl.pack(side=tk.LEFT)

        reset_btn = ttk.Button(
            bag_header,
            text="Desmarcar todo",
            style="Action.TButton",
            command=self.uncheck_all_day,
        )
        reset_btn.pack(side=tk.RIGHT)

        canvas_wrap = tk.Frame(bag_card, bg=self.bg_card)
        canvas_wrap.pack(fill=tk.BOTH, expand=True)

        self.checklist_canvas = tk.Canvas(
            canvas_wrap,
            bg=self.bg_card,
            highlightthickness=0,
            bd=0,
        )
        scrollbar = ttk.Scrollbar(
            canvas_wrap, orient=tk.VERTICAL, command=self.checklist_canvas.yview
        )
        self.checklist_inner = tk.Frame(self.checklist_canvas, bg=self.bg_card)

        self.checklist_inner.bind(
            "<Configure>",
            lambda _: self.checklist_canvas.configure(
                scrollregion=self.checklist_canvas.bbox("all")
            ),
        )
        self.canvas_window = self.checklist_canvas.create_window(
            (0, 0),
            window=self.checklist_inner,
            anchor="nw",
        )
        self.checklist_canvas.bind(
            "<Configure>",
            lambda e: self.checklist_canvas.itemconfig(self.canvas_window, width=e.width),
        )
        self.checklist_canvas.configure(yscrollcommand=scrollbar.set)

        self.checklist_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Tarjeta inferior derecha: Material de la asignatura seleccionada
        mat_card = tk.Frame(
            right_col,
            bg=self.bg_card,
            highlightbackground=self.border_color,
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        mat_card.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

        self.mat_title_lbl = ttk.Label(
            mat_card,
            text="Material de la asignatura",
            style="CardTitle.TLabel",
        )
        self.mat_title_lbl.pack(anchor="w", pady=(0, 8))

        add_row = tk.Frame(mat_card, bg=self.bg_card)
        add_row.pack(fill=tk.X, pady=(0, 8))

        self.new_item_var = tk.StringVar()
        self.new_item_entry = ttk.Entry(
            add_row, textvariable=self.new_item_var, font=("Segoe UI", 10)
        )
        self.new_item_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.new_item_entry.bind("<Return>", lambda _: self.add_material_item())

        ttk.Button(
            add_row,
            text="+ Añadir",
            style="Accent.TButton",
            command=self.add_material_item,
        ).pack(side=tk.RIGHT)

        mat_list_row = tk.Frame(mat_card, bg=self.bg_card)
        mat_list_row.pack(fill=tk.BOTH, expand=True)

        self.subject_items_listbox = tk.Listbox(
            mat_list_row,
            font=("Segoe UI", 10),
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=self.border_color,
            selectbackground="#E2E8F0",
            selectforeground=self.text_main,
            activestyle="none",
        )
        self.subject_items_listbox.pack(
            side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8)
        )
        self.subject_items_listbox.bind(
            "<Delete>", lambda _: self.delete_material_item()
        )

        ttk.Button(
            mat_list_row,
            text="Eliminar",
            style="Action.TButton",
            command=self.delete_material_item,
        ).pack(side=tk.RIGHT, anchor="n")

    def select_day(self, day: str):
        self.current_day = day

        for d, btn in self.day_buttons.items():
            if d == day:
                btn.configure(bg="#1E293B", fg="#FFFFFF")
            else:
                btn.configure(bg="#E2E8F0", fg=self.text_main)

        subjects = self.data["horario"].get(day, [])
        self.selected_subject = subjects[0] if subjects else None

        self.render_schedule()
        self.render_checklist()
        self.render_subject_material()

    def select_subject(self, subject: str):
        self.selected_subject = subject
        self.render_schedule()
        self.render_subject_material()

    def _day_checked_list(self, day: str) -> list[str]:
        return self.data["tachados"].setdefault(day, [])

    def _required_items_for_day(self, day: str) -> list[tuple[str, str]]:
        seen: set[tuple[str, str]] = set()
        result: list[tuple[str, str]] = []
        for subj in self.data["horario"].get(day, []):
            for item in self.data["material"].get(subj, []):
                key = (subj, item)
                if key not in seen:
                    seen.add(key)
                    result.append(key)
        return result

    def render_schedule(self):
        for widget in self.schedule_container.winfo_children():
            widget.destroy()

        subjects = self.data["horario"].get(self.current_day, [])
        if not subjects:
            ttk.Label(
                self.schedule_container,
                text="Sin clases registradas para este día.",
                style="Muted.TLabel",
            ).pack(anchor="w")
            return

        for idx, subj in enumerate(subjects, start=1):
            color = self.data["colores"].get(subj, "#5C6BC0")
            soft_bg = tint_hex(color, 0.87)
            badge_fg = contrasting_text_color(color)
            items_count = len(self.data["material"].get(subj, []))
            is_selected = subj == self.selected_subject

            card = tk.Frame(
                self.schedule_container,
                bg=soft_bg if is_selected else self.bg_subtle,
                highlightbackground=color if is_selected else self.border_color,
                highlightthickness=2 if is_selected else 1,
                padx=10,
                pady=7,
                cursor="hand2",
            )
            card.pack(fill=tk.X, pady=(0, 6))

            badge = tk.Label(
                card,
                text=f"{idx}ª",
                bg=color,
                fg=badge_fg,
                font=("Segoe UI", 9, "bold"),
                width=3,
                pady=2,
            )
            badge.pack(side=tk.LEFT, padx=(0, 10))

            name_lbl = tk.Label(
                card,
                text=format_subject(subj),
                bg=card["bg"],
                fg=self.text_main,
                font=("Segoe UI", 10, "bold" if is_selected else "normal"),
                anchor="w",
            )
            name_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

            count_text = f"{items_count} obj." if items_count != 1 else "1 obj."
            if items_count == 0:
                count_text = "Sin material"

            count_lbl = tk.Label(
                card,
                text=count_text,
                bg=card["bg"],
                fg=self.text_muted,
                font=("Segoe UI", 9),
            )
            count_lbl.pack(side=tk.RIGHT)

            for w in (card, badge, name_lbl, count_lbl):
                w.bind("<Button-1>", lambda _, s=subj: self.select_subject(s))

    def _item_key(self, subj: str, item: str) -> str:
        return f"{subj}::{item}"

    def render_checklist(self):
        for widget in self.checklist_inner.winfo_children():
            widget.destroy()
        self.check_vars.clear()

        day_label = DAY_LABELS[self.current_day]
        self.bag_title_lbl.configure(text=f"Mochila — {day_label}")

        required = self._required_items_for_day(self.current_day)
        checked_set = set(self._day_checked_list(self.current_day))

        if not required:
            ttk.Label(
                self.checklist_inner,
                text="Hoy no hay objetos asignados en las materias del horario.",
                style="Muted.TLabel",
            ).pack(anchor="w", pady=6)
            self.progress_lbl.configure(text="0 / 0 listos")
            return

        done_count = 0
        for subj, item in required:
            color = self.data["colores"].get(subj, "#5C6BC0")
            key = self._item_key(subj, item)
            is_checked = key in checked_set
            if is_checked:
                done_count += 1

            var = tk.BooleanVar(value=is_checked)
            self.check_vars[(subj, item)] = var

            row = tk.Frame(self.checklist_inner, bg=self.bg_card, pady=3)
            row.pack(fill=tk.X)

            dot = tk.Canvas(
                row, width=10, height=10, bg=self.bg_card, highlightthickness=0
            )
            dot.create_oval(1, 1, 9, 9, fill=color, outline=color)
            dot.pack(side=tk.LEFT, padx=(0, 8))

            cb = tk.Checkbutton(
                row,
                text=f"{item}  ({format_subject(subj)})",
                variable=var,
                bg=self.bg_card,
                fg=self.text_muted if is_checked else self.text_main,
                activebackground=self.bg_card,
                selectcolor=self.bg_card,
                font=("Segoe UI", 10, "overstrike" if is_checked else "normal"),
                anchor="w",
                command=lambda s=subj, it=item, v=var: self.toggle_item(s, it, v.get()),
            )
            cb.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.progress_lbl.configure(text=f"{done_count} / {len(required)} listos")

    def toggle_item(self, subj: str, item: str, checked: bool):
        checked_list = self._day_checked_list(self.current_day)
        key = self._item_key(subj, item)

        if checked and key not in checked_list:
            checked_list.append(key)
        elif not checked and key in checked_list:
            checked_list.remove(key)

        self.save_data()
        self.render_checklist()

    def uncheck_all_day(self):
        self.data["tachados"][self.current_day] = []
        self.save_data()
        self.render_checklist()

    def render_subject_material(self):
        self.subject_items_listbox.delete(0, tk.END)
        if not self.selected_subject:
            self.mat_title_lbl.configure(text="Material de la asignatura")
            return

        subj_name = format_subject(self.selected_subject)
        self.mat_title_lbl.configure(text=f"Material — {subj_name}")

        items = self.data["material"].get(self.selected_subject, [])
        for item in items:
            self.subject_items_listbox.insert(tk.END, item)

    def add_material_item(self):
        if not self.selected_subject:
            return
        text = self.new_item_var.get().strip()
        if not text:
            return

        items = self.data["material"].setdefault(self.selected_subject, [])
        if text not in items:
            items.append(text)
            self.save_data()

        self.new_item_var.set("")
        self.render_schedule()
        self.render_checklist()
        self.render_subject_material()

    def delete_material_item(self):
        if not self.selected_subject:
            return
        sel = self.subject_items_listbox.curselection()
        if not sel:
            return

        idx = sel[0]
        items = self.data["material"].get(self.selected_subject, [])
        if 0 <= idx < len(items):
            removed = items.pop(idx)
            key = self._item_key(self.selected_subject, removed)
            for day_list in self.data["tachados"].values():
                if key in day_list:
                    day_list.remove(key)

            self.save_data()
            self.render_schedule()
            self.render_checklist()
            self.render_subject_material()


if __name__ == "__main__":
    root = tk.Tk()
    IBagSchoolApp(root)
    root.mainloop()