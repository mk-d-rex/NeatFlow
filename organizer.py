import hashlib
import json
import shutil
import time
from pathlib import Path
from typing import Callable, Optional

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
        on_event: Optional[Callable[[str, str, int], None]] = None,
    ):
        self.target_dir = target_dir
        self.config = load_config(config_path)
        self.seen_hashes: dict[str, Path] = {}
        self.on_event = on_event  # callback(status, message, size_bytes)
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
        """Recursively hash files inside category folders so new duplicates are caught."""
        root_folders = {
            name.split("/")[0] for name in self.config["categories"].keys()
        } | {self.config["others_folder"]}

        for folder_name in root_folders:
            folder = self.target_dir / folder_name
            if not folder.exists():
                continue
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
            shutil.move(str(file_path), str(dest))
            original = self.seen_hashes[file_hash].name
            self._emit(
                "DUPLICATE",
                f"{file_path.name} -> {self.config['duplicates_folder']}/{dest.name} (matches {original})",
                file_size,
            )
            return

        # Category sorting
        category = self._get_category(file_path.suffix)
        dest_dir = self.target_dir / category
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = get_unique_destination(dest_dir, file_path.name)
        shutil.move(str(file_path), str(dest))
        self.seen_hashes[file_hash] = dest
        self._emit("MOVED", f"{file_path.name} -> {category}/{dest.name}", file_size)

    def sort_existing(self) -> None:
        for item in list(self.target_dir.iterdir()):
            if item.is_file():
                self.process_file(item)