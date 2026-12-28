from pathlib import Path
import sys
import time
from organizer import FileOrganizer
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer


class NeatFlowHandler(FileSystemEventHandler):
    def __init__(self, organizer: FileOrganizer):
        self.organizer = organizer

    def on_created(self, event):
        if not event.is_directory:
            self.organizer.process_file(Path(event.src_path))

    def on_moved(self, event):
        # Catches browser downloads that rename from .crdownload -> final extension
        if not event.is_directory:
            self.organizer.process_file(Path(event.dest_path))


def main():
    base_dir = Path(__file__).parent
    config_path = base_dir / "config.json"

    if len(sys.argv) > 1:
        watch_dir = Path(sys.argv[1]).resolve()
    else:
        watch_dir = Path.home() / "Downloads"

    watch_dir.mkdir(parents=True, exist_ok=True)

    print(f"Starting NeatFlow on: {watch_dir}")
    organizer = FileOrganizer(watch_dir, config_path)
    organizer.sort_existing()

    handler = NeatFlowHandler(organizer)
    observer = Observer()
    observer.schedule(handler, str(watch_dir), recursive=False)
    observer.start()

    print("Monitoring in real time. Press Ctrl+C to stop.\n")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping NeatFlow...")
        observer.stop()
    observer.join()


if __name__ == "__main__":
    main()