from datetime import datetime
from tkinter import Menu, filedialog, messagebox
from pathlib import Path
from tkinter import filedialog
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
        self.geometry("760x540")
        self.minsize(680, 480)
        self.configure(fg_color="#0F1115")

        self.config_path = Path(__file__).parent / "config.json"
        self.observer: Observer | None = None
        self.organizer: FileOrganizer | None = None
        self.is_watching = False

        self.moved_count = 0
        self.dup_count = 0
        self.saved_bytes = 0

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 10))

        title = ctk.CTkLabel(
            header,
            text="NeatFlow",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="#F5F7FA",
        )
        title.pack(side="left")

        self.status_badge = ctk.CTkLabel(
            header,
            text="● Idle",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#9CA3AF",
        )
        self.status_badge.pack(side="right")

        # Folder picker card
        folder_frame = ctk.CTkFrame(self, fg_color="#1A1D24", corner_radius=10)
        folder_frame.pack(fill="x", padx=24, pady=8)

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

        # Controls row (Start/Stop + Undo + Clear Log)
        controls = ctk.CTkFrame(self, fg_color="transparent")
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
            text="Undo",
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

        # Popup menu attached to the dropdown arrow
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
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.pack(fill="x", padx=24, pady=(4, 10))
        stats_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.moved_label = self._create_stat_card(stats_frame, 0, "Files Sorted", "0")
        self.dup_label = self._create_stat_card(stats_frame, 1, "Duplicates Caught", "0")
        self.saved_label = self._create_stat_card(stats_frame, 2, "Duplicate Size", "0.0 MB")

        # Activity Log
        ctk.CTkLabel(
            self,
            text="Live Activity Log",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#D1D5DB",
        ).pack(anchor="w", padx=24, pady=(6, 4))

        self.log_box = ctk.CTkTextbox(
            self,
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

    def show_undo_menu(self):
        x = self.undo_btn.winfo_rootx()
        y = self.undo_btn.winfo_rooty() + self.undo_btn.winfo_height() + 2
        self.undo_menu.tk_popup(x, y)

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