import json
import sys
from datetime import datetime
from pathlib import Path
from tkinter import Menu, filedialog, messagebox
import customtkinter as ctk
from organizer import FileOrganizer
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class UIEventHandler(FileSystemEventHandler):
    def __init__(self, organizer: FileOrganizer):
        self.organizer = organizer

    def on_created(self, event):
        if not event.is_directory:
            self.organizer.process_file(Path(event.src_path))

    def on_moved(self, event):
        if not event.is_directory:
            self.organizer.process_file(Path(event.dest_path))


class NeatFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("NeatFlow - Automated File Organizer")
        self.geometry("880x580")
        self.minsize(740, 500)
        self.configure(fg_color="#0F1115")

        if getattr(sys, "frozen", False):
            app_dir = Path(sys.executable).parent
        else:
            app_dir = Path(__file__).parent

        self.config_path = app_dir / "config.json"
        
        self.observer: Observer | None = None
        self.organizer: FileOrganizer | None = None
        self.is_watching = False
        self.sidebar_open = False
        self.current_page = "dashboard"

        self.moved_count = 0
        self.dup_count = 0
        self.saved_bytes = 0

        self.config_data = self._load_config()
        self._build_layout()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------- Config Helpers ----------
    def _load_config(self) -> dict:
        with open(self.config_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_config(self) -> None:
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config_data, f, indent=2)
        # Hot-reload config in active organizer so new rules apply immediately
        if self.organizer is not None:
            self.organizer.config = self.config_data

    # ---------- Main Shell (Top Bar + Collapsible Sidebar + Content) ----------
    def _build_layout(self):
        # Top Navigation Bar
        self.topbar = ctk.CTkFrame(self, fg_color="#14171D", height=52, corner_radius=0)
        self.topbar.pack(fill="x", side="top")
        self.topbar.pack_propagate(False)

        self.menu_btn = ctk.CTkButton(
            self.topbar,
            text="☰",
            width=42,
            height=36,
            font=ctk.CTkFont(size=18),
            fg_color="transparent",
            hover_color="#2B313E",
            command=self.toggle_sidebar,
        )
        self.menu_btn.pack(side="left", padx=(12, 8), pady=8)

        ctk.CTkLabel(
            self.topbar,
            text="NeatFlow",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#F5F7FA",
        ).pack(side="left")

        self.status_badge = ctk.CTkLabel(
            self.topbar,
            text="● Idle",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#9CA3AF",
        )
        self.status_badge.pack(side="right", padx=20)

        # Body container (Sidebar + Active Page)
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)

        # Collapsible Sidebar (hidden initially)
        self.sidebar = ctk.CTkFrame(self.body, fg_color="#161920", width=190, corner_radius=0)
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="MENU",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#6B7280",
        ).pack(anchor="w", padx=18, pady=(18, 8))

        self.nav_dashboard_btn = ctk.CTkButton(
            self.sidebar,
            text="Dashboard",
            anchor="w",
            height=38,
            fg_color="#1E3A8A",
            hover_color="#1D4ED8",
            command=lambda: self.show_page("dashboard"),
        )
        self.nav_dashboard_btn.pack(fill="x", padx=12, pady=4)

        self.nav_settings_btn = ctk.CTkButton(
            self.sidebar,
            text="Settings",
            anchor="w",
            height=38,
            fg_color="transparent",
            hover_color="#2B313E",
            command=lambda: self.show_page("settings"),
        )
        self.nav_settings_btn.pack(fill="x", padx=12, pady=4)

        ctk.CTkButton(
            self.sidebar,
            text="Export History (CSV)",
            anchor="w",
            height=38,
            fg_color="transparent",
            hover_color="#2B313E",
            command=self.export_history_csv,
        ).pack(fill="x", padx=12, pady=(16, 4))

        # Page container
        self.content_area = ctk.CTkFrame(self.body, fg_color="transparent")
        self.content_area.pack(side="left", fill="both", expand=True)

        self.dashboard_page = ctk.CTkFrame(self.content_area, fg_color="transparent")
        self.settings_page = ctk.CTkFrame(self.content_area, fg_color="transparent")

        self._build_dashboard_page()
        self._build_settings_page()
        self.show_page("dashboard")

    def toggle_sidebar(self):
        if self.sidebar_open:
            self.sidebar.pack_forget()
            self.sidebar_open = False
        else:
            self.sidebar.pack(side="left", fill="y", before=self.content_area)
            self.sidebar_open = True

    def show_page(self, page_name: str):
        self.current_page = page_name
        self.dashboard_page.pack_forget()
        self.settings_page.pack_forget()

        if page_name == "dashboard":
            self.dashboard_page.pack(fill="both", expand=True)
            self.nav_dashboard_btn.configure(fg_color="#1E3A8A")
            self.nav_settings_btn.configure(fg_color="transparent")
        elif page_name == "settings":
            self.settings_page.pack(fill="both", expand=True)
            self.nav_dashboard_btn.configure(fg_color="transparent")
            self.nav_settings_btn.configure(fg_color="#1E3A8A")
            self._render_extensions_list()

    # ---------- Dashboard Page ----------
    def _build_dashboard_page(self):
        parent = self.dashboard_page

        folder_frame = ctk.CTkFrame(parent, fg_color="#1A1D24", corner_radius=10)
        folder_frame.pack(fill="x", padx=24, pady=(18, 8))

        ctk.CTkLabel(
            folder_frame,
            text="Folder to Monitor",
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
        ).pack(anchor="w", padx=16, pady=(12, 2))

        picker_row = ctk.CTkFrame(folder_frame, fg_color="transparent")
        picker_row.pack(fill="x", padx=16, pady=(0, 14))

        self.folder_var = ctk.StringVar(value=str(Path.home() / "Downloads"))
        self.folder_entry = ctk.CTkEntry(
            picker_row,
            textvariable=self.folder_var,
            fg_color="#0F1115",
            border_color="#2D3340",
            height=36,
        )
        self.folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            picker_row,
            text="Browse...",
            width=100,
            height=36,
            fg_color="#2B313E",
            hover_color="#3B4252",
            command=self.browse_folder,
        ).pack(side="left")

        # Controls row (Start/Stop + Split Undo Button + Clear Log)
        controls = ctk.CTkFrame(parent, fg_color="transparent")
        controls.pack(fill="x", padx=24, pady=10)

        self.toggle_btn = ctk.CTkButton(
            controls,
            text="Start Organizing",
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=self.toggle_monitoring,
        )
        self.toggle_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # Split button container: Undo Last Move + Dropdown Arrow
        undo_group = ctk.CTkFrame(controls, fg_color="transparent")
        undo_group.pack(side="left", padx=(0, 10))

        self.undo_btn = ctk.CTkButton(
            undo_group,
            text="Undo Last Move",
            width=125,
            height=40,
            corner_radius=6,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1E3A8A",
            hover_color="#1D4ED8",
            command=self.undo_last_action,
        )
        self.undo_btn.pack(side="left")

        self.undo_menu_btn = ctk.CTkButton(
            undo_group,
            text="▾",
            width=30,
            height=40,
            corner_radius=6,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#1E3A8A",
            hover_color="#1D4ED8",
            command=self.show_undo_menu,
        )
        self.undo_menu_btn.pack(side="left", padx=(1, 0))

        self.undo_menu = Menu(
            self,
            tearoff=0,
            bg="#1A1D24",
            fg="#F5F7FA",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            bd=0,
            font=("Segoe UI", 10),
        )
        self.undo_menu.add_command(label="Undo Last Move", command=self.undo_last_action)
        self.undo_menu.add_separator()
        self.undo_menu.add_command(label="Undo All Moves...", command=self.undo_all_actions)

        ctk.CTkButton(
            controls,
            text="Clear Log",
            width=100,
            height=40,
            fg_color="#1A1D24",
            hover_color="#2B313E",
            command=self.clear_log,
        ).pack(side="left")

        # Stats row
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=24, pady=(4, 10))
        stats_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.moved_label = self._create_stat_card(stats_frame, 0, "Files Sorted", "0")
        self.dup_label = self._create_stat_card(stats_frame, 1, "Duplicates Caught", "0")
        self.saved_label = self._create_stat_card(stats_frame, 2, "Duplicate Size", "0.0 MB")

        ctk.CTkLabel(
            parent,
            text="Live Activity Log",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#D1D5DB",
        ).pack(anchor="w", padx=24, pady=(6, 4))

        self.log_box = ctk.CTkTextbox(
            parent,
            fg_color="#14171D",
            text_color="#E5E7EB",
            font=ctk.CTkFont(family="Consolas", size=12),
            corner_radius=10,
        )
        self.log_box.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.log_box.configure(state="disabled")

    def _create_stat_card(self, parent, col, title, initial):
        card = ctk.CTkFrame(parent, fg_color="#1A1D24", corner_radius=10)
        card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0 if col == 2 else 6))
        val_label = ctk.CTkLabel(
            card,
            text=initial,
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#F5F7FA",
        )
        val_label.pack(pady=(12, 0))
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF",
        ).pack(pady=(0, 12))
        return val_label

    # ---------- Settings -> Extensions Page ----------
    def _build_settings_page(self):
        parent = self.settings_page

        ctk.CTkLabel(
            parent,
            text="Settings",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#F5F7FA",
        ).pack(anchor="w", padx=24, pady=(18, 2))

        ctk.CTkLabel(
            parent,
            text="Manage categories, file extensions, and custom default destination folders.",
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
        ).pack(anchor="w", padx=24, pady=(0, 10))

        self.settings_tabs = ctk.CTkTabview(
            parent,
            fg_color="#14171D",
            segmented_button_fg_color="#1A1D24",
            segmented_button_selected_color="#1E3A8A",
            segmented_button_selected_hover_color="#1D4ED8",
            segmented_button_unselected_color="#1A1D24",
            segmented_button_unselected_hover_color="#2B313E",
        )
        self.settings_tabs.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        ext_tab = self.settings_tabs.add("Extensions")
        paths_tab = self.settings_tabs.add("Destination Paths")

        kw_tab = self.settings_tabs.add("Keywords")

        # ---------- Tab 3: Keyword-Based Rules ----------
        kw_card = ctk.CTkFrame(kw_tab, fg_color="#1A1D24", corner_radius=10)
        kw_card.pack(fill="x", padx=12, pady=(10, 10))

        kw_row = ctk.CTkFrame(kw_card, fg_color="transparent")
        kw_row.pack(fill="x", padx=16, pady=12)

        ctk.CTkLabel(kw_row, text="If filename contains:", text_color="#D1D5DB").pack(side="left", padx=(0, 8))
        self.new_kw_var = ctk.StringVar()
        self.new_kw_entry = ctk.CTkEntry(
            kw_row,
            textvariable=self.new_kw_var,
            placeholder_text="e.g. resume, invoice, gate",
            fg_color="#0F1115",
            border_color="#2D3340",
            width=180,
            height=34,
        )
        self.new_kw_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(kw_row, text="→ Move to:", text_color="#D1D5DB").pack(side="left", padx=(0, 8))
        self.new_kw_cat_var = ctk.StringVar()
        self.new_kw_cat_entry = ctk.CTkEntry(
            kw_row,
            textvariable=self.new_kw_cat_var,
            placeholder_text="e.g. College/Notes",
            fg_color="#0F1115",
            border_color="#2D3340",
            width=170,
            height=34,
        )
        self.new_kw_cat_entry.pack(side="left", padx=(0, 10))
        self.new_kw_cat_entry.bind("<Return>", lambda _: self.add_keyword_rule())

        ctk.CTkButton(
            kw_row, text="+ Add Rule", width=110, height=34,
            fg_color="#16A34A", hover_color="#15803D", command=self.add_keyword_rule,
        ).pack(side="left")

        self.kw_list_frame = ctk.CTkScrollableFrame(kw_tab, fg_color="#0F1115", corner_radius=8)
        self.kw_list_frame.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self._render_keyword_rules()

        # ---------- Tab 1: Categories & Extensions ----------
        control_card = ctk.CTkFrame(ext_tab, fg_color="#1A1D24", corner_radius=10)
        control_card.pack(fill="x", padx=12, pady=(10, 10))

        cat_row = ctk.CTkFrame(control_card, fg_color="transparent")
        cat_row.pack(fill="x", padx=16, pady=(12, 6))

        ctk.CTkLabel(cat_row, text="New Category:", text_color="#D1D5DB").pack(side="left", padx=(0, 8))
        self.new_cat_var = ctk.StringVar()
        self.new_cat_entry = ctk.CTkEntry(
            cat_row,
            textvariable=self.new_cat_var,
            placeholder_text="e.g. College/Notes or Code/Rust",
            fg_color="#0F1115",
            border_color="#2D3340",
            width=220,
            height=34,
        )
        self.new_cat_entry.pack(side="left", padx=(0, 10))
        self.new_cat_entry.bind("<Return>", lambda _: self.add_category())

        ctk.CTkButton(
            cat_row, text="+ Add Category", width=125, height=34,
            fg_color="#1E3A8A", hover_color="#1D4ED8", command=self.add_category,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            cat_row, text="Delete Selected", width=115, height=34,
            fg_color="#7F1D1D", hover_color="#991B1B", command=self.delete_category,
        ).pack(side="left")

        row = ctk.CTkFrame(control_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(6, 12))

        ctk.CTkLabel(row, text="Category:", text_color="#D1D5DB").pack(side="left", padx=(0, 8))
        categories = list(self.config_data["categories"].keys())
        self.selected_category_var = ctk.StringVar(value=categories[0] if categories else "")
        self.category_dropdown = ctk.CTkOptionMenu(
            row, variable=self.selected_category_var, values=categories, width=180,
            fg_color="#0F1115", button_color="#2B313E", button_hover_color="#3B4252",
            command=lambda _: self._render_extensions_list(),
        )
        self.category_dropdown.pack(side="left", padx=(0, 14))

        self.new_ext_var = ctk.StringVar()
        self.new_ext_entry = ctk.CTkEntry(
            row, textvariable=self.new_ext_var, placeholder_text="e.g. .pkt or asm",
            fg_color="#0F1115", border_color="#2D3340", width=150, height=34,
        )
        self.new_ext_entry.pack(side="left", padx=(0, 10))
        self.new_ext_entry.bind("<Return>", lambda _: self.add_extension())

        ctk.CTkButton(
            row, text="+ Add Extension", width=125, height=34,
            fg_color="#16A34A", hover_color="#15803D", command=self.add_extension,
        ).pack(side="left")

        self.ext_list_frame = ctk.CTkScrollableFrame(ext_tab, fg_color="#0F1115", corner_radius=8)
        self.ext_list_frame.pack(fill="both", expand=True, padx=12, pady=(4, 10))

        # ---------- Tab 2: Default Destination Paths ----------
        ctk.CTkLabel(
            paths_tab,
            text="Override where each category saves files. Leave blank/reset to use a subfolder inside the watched folder.",
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
        ).pack(anchor="w", padx=12, pady=(10, 6))

        self.paths_list_frame = ctk.CTkScrollableFrame(paths_tab, fg_color="#0F1115", corner_radius=8)
        self.paths_list_frame.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self._render_paths_list()

    def _render_extensions_list(self):
        for widget in self.ext_list_frame.winfo_children():
            widget.destroy()

        category = self.selected_category_var.get()
        exts = self.config_data["categories"].get(category, [])

        if not exts:
            ctk.CTkLabel(
                self.ext_list_frame,
                text="No extensions assigned to this category yet.",
                text_color="#6B7280",
            ).pack(pady=20)
            return

        for ext in exts:
            item = ctk.CTkFrame(self.ext_list_frame, fg_color="#1A1D24", corner_radius=8)
            item.pack(fill="x", padx=8, pady=4)

            ctk.CTkLabel(
                item,
                text=ext,
                font=ctk.CTkFont(family="Consolas", size=14, weight="bold"),
                text_color="#F5F7FA",
            ).pack(side="left", padx=16, pady=10)

            ctk.CTkButton(
                item,
                text="Remove",
                width=80,
                height=28,
                fg_color="#7F1D1D",
                hover_color="#991B1B",
                command=lambda e=ext: self.remove_extension(e),
            ).pack(side="right", padx=12, pady=8)

    def _render_paths_list(self):
        for widget in self.paths_list_frame.winfo_children():
            widget.destroy()

        custom_paths = self.config_data.setdefault("category_paths", {})
        for category in self.config_data["categories"].keys():
            row = ctk.CTkFrame(self.paths_list_frame, fg_color="#1A1D24", corner_radius=8)
            row.pack(fill="x", padx=6, pady=4)

            ctk.CTkLabel(
                row,
                text=category,
                width=130,
                anchor="w",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color="#F5F7FA",
            ).pack(side="left", padx=(14, 8), pady=10)

            current_path = custom_paths.get(category, "")
            path_label = ctk.CTkLabel(
                row,
                text=current_path if current_path else "(Default subfolder in watched folder)",
                anchor="w",
                font=ctk.CTkFont(family="Consolas", size=11),
                text_color="#22C55E" if current_path else "#6B7280",
            )
            path_label.pack(side="left", fill="x", expand=True, padx=4)

            ctk.CTkButton(
                row, text="Reset", width=60, height=28,
                fg_color="#374151", hover_color="#4B5563",
                command=lambda c=category: self.reset_category_path(c),
            ).pack(side="right", padx=(4, 10), pady=8)

            ctk.CTkButton(
                row, text="Browse...", width=80, height=28,
                fg_color="#1E3A8A", hover_color="#1D4ED8",
                command=lambda c=category: self.set_category_path(c),
            ).pack(side="right", padx=4, pady=8)

    def set_category_path(self, category: str):
        selected = filedialog.askdirectory(title=f"Select default folder for {category}")
        if not selected:
            return
        self.config_data.setdefault("category_paths", {})[category] = str(Path(selected).resolve())
        self._save_config()
        self._render_paths_list()
        self._append_log(f"[SETTINGS] {category} destination -> {selected}")

    def reset_category_path(self, category: str):
        custom_paths = self.config_data.setdefault("category_paths", {})
        if category in custom_paths:
            del custom_paths[category]
            self._save_config()
            self._render_paths_list()
            self._append_log(f"[SETTINGS] Reset {category} to default subfolder.")

    def add_category(self):
        raw = self.new_cat_var.get().strip().replace("\\", "/")
        raw = raw.strip("/")
        if not raw:
            return

        invalid_chars = set(':*?"<>|')
        if any(ch in invalid_chars for ch in raw):
            messagebox.showwarning(
                "Invalid Category Name",
                "Folder names cannot contain : * ? \" < > |",
            )
            return

        if raw in self.config_data["categories"]:
            messagebox.showinfo("Exists", f"Category '{raw}' already exists.")
            return

        self.config_data["categories"][raw] = []
        self._save_config()

        categories = list(self.config_data["categories"].keys())
        self.category_dropdown.configure(values=categories)
        self.selected_category_var.set(raw)
        self.new_cat_var.set("")
        self._render_extensions_list()
        self._render_paths_list()  # Adds the new custom category to Destination Paths
        self._append_log(f"[SETTINGS] Added category: {raw}")

    def delete_category(self):
        category = self.selected_category_var.get()
        categories = list(self.config_data["categories"].keys())
        if len(categories) <= 1:
            messagebox.showwarning(
                "Cannot Delete",
                "At least one category must remain.",
            )
            return

        confirmed = messagebox.askyesno(
            "Delete Category",
            f"Delete category '{category}' and its extension mappings from config.json?\n(Existing folders on disk will not be deleted.)",
        )
        if not confirmed:
            return

        del self.config_data["categories"][category]
        # Clean up any custom destination path assigned to the deleted category
        self.config_data.get("category_paths", {}).pop(category, None)
        self._save_config()

        updated_categories = list(self.config_data["categories"].keys())
        self.category_dropdown.configure(values=updated_categories)
        self.selected_category_var.set(updated_categories[0])
        self._render_extensions_list()
        self._render_paths_list()  # Removes it from Destination Paths immediately
        self._append_log(f"[SETTINGS] Deleted category: {category}")
     
    def add_extension(self):
        category = self.selected_category_var.get()
        raw = self.new_ext_var.get().strip().lower()
        if not raw:
            return
        if not raw.startswith("."):
            raw = f".{raw}"
        if len(raw) < 2 or " " in raw:
            messagebox.showwarning("Invalid Extension", "Enter a valid extension like .pdf or .pkt")
            return

        # Warn if extension already belongs to another category
        for cat_name, ext_list in self.config_data["categories"].items():
            if raw in ext_list:
                messagebox.showinfo(
                    "Already Assigned",
                    f"{raw} is already assigned to '{cat_name}'. Remove it there first if you want to move it.",
                )
                return

        self.config_data["categories"][category].append(raw)
        self._save_config()
        self.new_ext_var.set("")
        self._render_extensions_list()
        self._append_log(f"[SETTINGS] Added {raw} -> {category}")

    def remove_extension(self, ext: str):
        category = self.selected_category_var.get()
        ext_list = self.config_data["categories"].get(category, [])
        if ext in ext_list:
            ext_list.remove(ext)
            self._save_config()
            self._render_extensions_list()
            self._append_log(f"[SETTINGS] Removed {ext} from {category}")

    # ---------- Organizer Actions ----------
    def browse_folder(self):
        selected = filedialog.askdirectory(initialdir=self.folder_var.get())
        if selected:
            self.folder_var.set(selected)

    def _append_log(self, text: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{timestamp}] {text}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def handle_organizer_event(self, status: str, message: str, size_bytes: int):
        def update():
            if status == "MOVED":
                self.moved_count += 1
                self.moved_label.configure(text=str(self.moved_count))
            elif status == "DUPLICATE":
                self.dup_count += 1
                self.saved_bytes += size_bytes
                self.dup_label.configure(text=str(self.dup_count))
                mb = self.saved_bytes / (1024 * 1024)
                self.saved_label.configure(text=f"{mb:.2f} MB")
            self._append_log(f"[{status}] {message}")

        self.after(0, update)

    def show_undo_menu(self):
        x = self.undo_btn.winfo_rootx()
        y = self.undo_btn.winfo_rooty() + self.undo_btn.winfo_height() + 2
        self.undo_menu.tk_popup(x, y)

    def undo_last_action(self):
        if self.organizer is None:
            target_dir = Path(self.folder_var.get()).resolve()
            self.organizer = FileOrganizer(
                target_dir, self.config_path, on_event=self.handle_organizer_event
            )
        action = self.organizer.undo_last_move()
        if action:
            if action["status"] == "MOVED" and self.moved_count > 0:
                self.moved_count -= 1
                self.moved_label.configure(text=str(self.moved_count))
            elif action["status"] == "DUPLICATE" and self.dup_count > 0:
                self.dup_count -= 1
                self.saved_bytes = max(0, self.saved_bytes - action["size_bytes"])
                self.dup_label.configure(text=str(self.dup_count))
                mb = self.saved_bytes / (1024 * 1024)
                self.saved_label.configure(text=f"{mb:.2f} MB")

    def export_history_csv(self):
        if self.organizer is None:
            target_dir = Path(self.folder_var.get()).resolve()
            self.organizer = FileOrganizer(
                target_dir, self.config_path, on_event=self.handle_organizer_event
            )

        default_name = f"neatflow_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        save_path = filedialog.asksaveasfilename(
            title="Export History to CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not save_path:
            return

        try:
            count = self.organizer.history.export_to_csv(Path(save_path))
            self._append_log(f"[EXPORT] Saved {count} record(s) to {save_path}")
            messagebox.showinfo(
                "Export Complete",
                f"Exported {count} action record(s) to:\n{save_path}",
            )
        except Exception as exc:
            messagebox.showerror("Export Failed", f"Could not export CSV:\n{exc}")

    def undo_all_actions(self):
        if self.organizer is None:
            target_dir = Path(self.folder_var.get()).resolve()
            self.organizer = FileOrganizer(
                target_dir, self.config_path, on_event=self.handle_organizer_event
            )

        pending = self.organizer.history.get_all_pending_actions()
        if not pending:
            self._append_log("[INFO] Nothing to undo.")
            return

        confirmed = messagebox.askyesno(
            "Undo All Moves",
            f"Restore all {len(pending)} file(s) back to their original locations?",
        )
        if not confirmed:
            return

        restored = self.organizer.undo_all_moves()
        for action in restored:
            if action["status"] == "MOVED" and self.moved_count > 0:
                self.moved_count -= 1
            elif action["status"] == "DUPLICATE" and self.dup_count > 0:
                self.dup_count -= 1
                self.saved_bytes = max(0, self.saved_bytes - action["size_bytes"])

        self.moved_label.configure(text=str(self.moved_count))
        self.dup_label.configure(text=str(self.dup_count))
        mb = self.saved_bytes / (1024 * 1024)
        self.saved_label.configure(text=f"{mb:.2f} MB")

    def toggle_monitoring(self):
        if self.is_watching:
            self.stop_monitoring()
        else:
            self.start_monitoring()

    def start_monitoring(self):
        target_dir = Path(self.folder_var.get()).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)

        self.organizer = FileOrganizer(
            target_dir, self.config_path, on_event=self.handle_organizer_event
        )
        self._append_log(f"Started monitoring: {target_dir}")
        self.organizer.sort_existing()

        handler = UIEventHandler(self.organizer)
        self.observer = Observer()
        self.observer.schedule(handler, str(target_dir), recursive=False)
        self.observer.start()

        self.is_watching = True
        self.folder_entry.configure(state="disabled")
        self.toggle_btn.configure(text="Stop Organizing", fg_color="#374151", hover_color="#4B5563")
        self.status_badge.configure(text="● Watching Live", text_color="#22C55E")

    def stop_monitoring(self):
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None

        self.is_watching = False
        self.folder_entry.configure(state="normal")
        self.toggle_btn.configure(text="Start Organizing", fg_color="#DC2626", hover_color="#B91C1C")
        self.status_badge.configure(text="● Idle", text_color="#9CA3AF")
        self._append_log("Monitoring stopped.")

    def _render_keyword_rules(self):
        for widget in self.kw_list_frame.winfo_children():
            widget.destroy()

        rules = self.config_data.setdefault("keyword_rules", {})
        if not rules:
            ctk.CTkLabel(
                self.kw_list_frame,
                text="No keyword rules yet. Add one above (e.g. 'resume' → 'Documents/Resumes').",
                text_color="#6B7280",
            ).pack(pady=20)
            return

        for keyword, category in rules.items():
            row = ctk.CTkFrame(self.kw_list_frame, fg_color="#1A1D24", corner_radius=8)
            row.pack(fill="x", padx=6, pady=4)

            ctk.CTkLabel(
                row,
                text=f'"{keyword}"  →  {category}',
                anchor="w",
                font=ctk.CTkFont(family="Consolas", size=13, weight="bold"),
                text_color="#F5F7FA",
            ).pack(side="left", padx=14, pady=10)

            ctk.CTkButton(
                row, text="Remove", width=80, height=28,
                fg_color="#7F1D1D", hover_color="#991B1B",
                command=lambda k=keyword: self.remove_keyword_rule(k),
            ).pack(side="right", padx=12, pady=8)

    def add_keyword_rule(self):
        keyword = self.new_kw_var.get().strip().lower()
        category = self.new_kw_cat_var.get().strip().replace("\\", "/").strip("/")
        if not keyword or not category:
            messagebox.showwarning("Missing Input", "Enter both a keyword and a target category.")
            return

        invalid_chars = set(':*?"<>|')
        if any(ch in invalid_chars for ch in category):
            messagebox.showwarning("Invalid Category", "Folder names cannot contain : * ? \" < > |")
            return

        self.config_data.setdefault("keyword_rules", {})[keyword] = category
        self._save_config()
        self.new_kw_var.set("")
        self.new_kw_cat_var.set("")
        self._render_keyword_rules()
        self._append_log(f'[SETTINGS] Keyword rule added: "{keyword}" -> {category}')

    def remove_keyword_rule(self, keyword: str):
        rules = self.config_data.setdefault("keyword_rules", {})
        if keyword in rules:
            del rules[keyword]
            self._save_config()
            self._render_keyword_rules()
            self._append_log(f'[SETTINGS] Removed keyword rule: "{keyword}"')

    def clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def on_close(self):
        if self.is_watching:
            self.stop_monitoring()
        self.destroy()


if __name__ == "__main__":
    app = NeatFlowApp()
    app.mainloop()