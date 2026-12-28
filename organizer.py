import hashlib
import json
import shutil
import time
import re
from pathlib import Path
from typing import Callable, Optional
from history import ActionHistory

TEMP_EXTENSIONS = {".crdownload", ".part", ".tmp"}


def load_config(config_path: Path) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_sha256(file_path: Path, chunk_size: int = 8192) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def get_unique_destination(dest_folder: Path, filename: str) -> Path:
    target = dest_folder / filename
    if not target.exists():
        return target
    stem = target.stem
    suffix = target.suffix
    counter = 1
    while True:
        candidate = dest_folder / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


class FileOrganizer:
    def __init__(
        self,
        target_dir: Path,
        config_path: Path,
        db_path: Optional[Path] = None,
        on_event: Optional[Callable[[str, str, int], None]] = None,
    ):
        self.target_dir = target_dir
        self.config = load_config(config_path)
        self.seen_hashes: dict[str, Path] = {}
        self.on_event = on_event  # callback(status, message, size_bytes)
        self.history = ActionHistory(db_path or (config_path.parent / "neatflow_history.db"))
        self.recently_undone: dict[str, float] = {}
        self._index_existing_files()

    def _emit(self, status: str, message: str, size_bytes: int = 0) -> None:
        print(f"[{status}] {message}")
        if self.on_event:
            self.on_event(status, message, size_bytes)

    def _get_category(self, ext: str) -> str:
        ext = ext.lower()
        for category, extensions in self.config["categories"].items():
            if ext in extensions:
                return category
        return self.config["others_folder"]

    def _index_existing_files(self) -> None:
        """Recursively hash files inside category folders and custom paths."""
        folders_to_scan = [
            self.target_dir / name.split("/")[0]
            for name in self.config["categories"].keys()
        ]
        folders_to_scan.append(self.target_dir / self.config["others_folder"])

        # Also include any custom default destination paths
        for custom_path in self.config.get("category_paths", {}).values():
            if custom_path:
                folders_to_scan.append(Path(custom_path))

        seen_dirs = set()
        for folder in folders_to_scan:
            resolved = folder.resolve()
            if resolved in seen_dirs or not folder.exists():
                continue
            seen_dirs.add(resolved)
            for file_path in folder.rglob("*"):
                if file_path.is_file():
                    try:
                        file_hash = compute_sha256(file_path)
                        self.seen_hashes[file_hash] = file_path
                    except OSError:
                        pass

    def process_file(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            return
        if file_path.suffix.lower() in TEMP_EXTENSIONS:
            return
        if file_path.parent != self.target_dir:
            return

        # Prevent watchdog from immediately re-sorting a file we just undid
        resolved = str(file_path.resolve())
        undone_time = self.recently_undone.get(resolved)
        if undone_time and (time.time() - undone_time) < 3.0:
            return

        time.sleep(0.5)
        if not file_path.exists():
            return

        try:
            file_size = file_path.stat().st_size
            file_hash = compute_sha256(file_path)
        except PermissionError:
            self._emit("SKIP", f"File still in use: {file_path.name}")
            return

        # Duplicate check
        if file_hash in self.seen_hashes:
            dup_dir = self.target_dir / self.config["duplicates_folder"]
            dup_dir.mkdir(parents=True, exist_ok=True)
            dest = get_unique_destination(dup_dir, file_path.name)
            original_path = file_path.resolve()
            try:
                shutil.move(str(file_path), str(dest))
            except FileNotFoundError:
                return
            self.history.log_action("DUPLICATE", original_path, dest.resolve(), file_hash, file_size)
            original_name = self.seen_hashes[file_hash].name
            self._emit(
                "DUPLICATE",
                f"{file_path.name} -> {self.config['duplicates_folder']}/{dest.name} (matches {original_name})",
                file_size,
            )
            return

        # Priority: 1. Keyword match on filename -> 2. Extension fallback
        category = self._get_keyword_category(file_path.name) or self._get_category(file_path.suffix)
        custom_path = self.config.get("category_paths", {}).get(category)
        if custom_path:
            dest_dir = Path(custom_path)
            dest_label = str(dest_dir)
        else:
            dest_dir = self.target_dir / category
            dest_label = category

        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = get_unique_destination(dest_dir, file_path.name)
        original_path = file_path.resolve()
        try:
            shutil.move(str(file_path), str(dest))
        except FileNotFoundError:
            return
        self.seen_hashes[file_hash] = dest
        self.history.log_action("MOVED", original_path, dest.resolve(), file_hash, file_size)
        self._emit("MOVED", f"{file_path.name} -> {dest_label}/{dest.name}", file_size)

    def undo_last_move(self) -> Optional[dict]:
        """Restores the most recently moved or quarantined file from SQLite history."""
        action = self.history.get_last_action()
        if not action:
            self._emit("INFO", "Nothing to undo.")
            return None

        src = Path(action["new_path"])
        dest = Path(action["original_path"])

        if not src.exists():
            self.history.mark_undone(action["id"])
            self._emit("SKIP", f"Cannot undo; file no longer exists: {src.name}")
            return None

        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest = get_unique_destination(dest.parent, dest.name)

        # Mark as recently undone before moving back so watchdog ignores it
        self.recently_undone[str(dest.resolve())] = time.time()
        shutil.move(str(src), str(dest))
        self.history.mark_undone(action["id"])

        # Remove hash only if it was an original move (not a duplicate)
        if action["status"] == "MOVED":
            self.seen_hashes.pop(action["sha256_hash"], None)

        self._emit("UNDONE", f"Restored {src.name} -> {dest.parent.name}/{dest.name}", action["size_bytes"])
        return action

    def sort_existing(self) -> None:
        for item in list(self.target_dir.iterdir()):
            if item.is_file():
                self.process_file(item)

    def undo_all_moves(self) -> list[dict]:
        """Restores all un-undone actions in reverse chronological order."""
        actions = self.history.get_all_pending_actions()
        if not actions:
            self._emit("INFO", "Nothing to undo.")
            return []

        restored = []
        for action in actions:
            src = Path(action["new_path"])
            dest = Path(action["original_path"])

            if not src.exists():
                self.history.mark_undone(action["id"])
                continue

            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                dest = get_unique_destination(dest.parent, dest.name)

            self.recently_undone[str(dest.resolve())] = time.time()
            shutil.move(str(src), str(dest))
            self.history.mark_undone(action["id"])

            if action["status"] == "MOVED":
                self.seen_hashes.pop(action["sha256_hash"], None)

            restored.append(action)

        self._emit("UNDONE", f"Restored {len(restored)} file(s) to their original locations.")
        return restored

    def _get_keyword_category(self, filename: str) -> Optional[str]:
        """Matches keywords as whole words (ignoring underscores/hyphens/dots)."""
        # Replace separators with spaces so 'CS_GATE2027_Syllabus' -> 'cs gate2027 syllabus'
        normalized = re.sub(r"[_\-\.\(\)\[\]]+", " ", filename.lower())
        tokens = set(normalized.split())

        for keyword, category in self.config.get("keyword_rules", {}).items():
            kw = re.sub(r"[_\-\.\(\)\[\]]+", " ", keyword.strip().lower()).strip()
            if not kw:
                continue
            # Multi-word keyword (e.g. "question paper"): phrase match with word boundaries
            if " " in kw:
                if re.search(rf"\b{re.escape(kw)}\b", normalized):
                    return category
            # Single-word keyword (e.g. "lab"): exact token match only
            elif kw in tokens:
                return category
        return None