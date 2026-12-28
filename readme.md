# NeatFlow

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![UI](https://img.shields.io/badge/UI-CustomTkinter-1E3A8A)
![Database](https://img.shields.io/badge/Database-SQLite3-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

**NeatFlow** is a lightweight, real-time automated file organizer and cryptographic duplicate detector with a modern dark-mode desktop interface. Built for both everyday users and developers, it monitors directories like `Downloads` in real time, sorts incoming files into customizable (and nested) category folders, flags exact duplicates using **SHA-256 hashing**, and logs every operation to **SQLite** for safe, one-click **Undo / Undo All** recovery.

---

## Table of Contents

- [Features](#-features)
- [How It Works (Architecture)](#-how-it-works-architecture)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
- [Usage](#-usage)
  - [Desktop GUI (Recommended)](#desktop-gui-recommended)
  - [Command-Line Interface (Headless)](#command-line-interface-headless)
- [Configuration (`config.json`)](#-configuration-configjson)
- [Key Technical Highlights](#-key-technical-highlights)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [License](#-license)

---

## ✨ Features

* **Real-Time Folder Monitoring:** Uses OS-level filesystem event hooks (`watchdog`) instead of resource-heavy polling loops to sort files the moment they finish downloading (safely ignoring temporary `.crdownload`, `.part`, and `.tmp` files).
* **Nested Rule-Based Sorting:** Automatically organizes files into clean categories—including dedicated, nested subfolders for programming languages (`Code/CPP`, `Code/C`, `Code/Python`, `Code/Java`, `Code/CSharp`, `Code/Web`, `Code/SQL_and_Data`).
* **SHA-256 Duplicate Detection:** Computes chunked cryptographic SHA-256 hashes (memory-safe for large files) and recursively indexes existing category folders to catch exact duplicate files—even if they have been renamed (e.g., `assignment.pdf` vs. `assignment (1).pdf`). Duplicates are safely quarantined in `_Duplicates/`.
* **Persistent SQLite Action History:** Every file move and duplicate quarantine is recorded in a local `neatflow_history.db` database with timestamps, original/new paths, file sizes, and hashes.
* **Safe Split-Button Undo (`Undo Last Move` / `Undo All`):**
  * Restore the single most recent move with one click.
  * Use the dropdown menu to trigger **Undo All Moves...** (protected by a confirmation dialog) to safely revert an entire batch of operations—even after restarting the app.
  * Includes a cooldown guard so `watchdog` does not immediately re-sort a file that was just restored.
* **Modern Dark-Mode Desktop UI:** Built with `CustomTkinter` so non-programmers can browse for any folder, toggle real-time monitoring, view live counters (**Files Sorted**, **Duplicates Caught**, **Duplicate Size**), and inspect a real-time timestamped activity log.
* **Collision-Safe Renaming:** Automatically appends numeric suffixes (`file (1).ext`) when moving a file whose name already exists in the destination folder, preventing accidental overwrites.

---

## 🏗 How It Works (Architecture)

```text
  [ New File Added / Download Completed ]
                    │
                    ▼
        ┌───────────────────────┐
        │   Watchdog Observer   │  (Background Thread - Event-Driven I/O)
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │     FileOrganizer     │  (organizer.py)
        │  1. Ignore temp locks │
        │  2. Chunked SHA-256   │
        │  3. Check seen_hashes │
        └─────┬───────────┬─────┘
              │           │
     [Match]  │           │  [Unique]
              ▼           ▼
       _Duplicates/   Category/Subfolder (e.g., Code/CPP/)
              │           │
              └─────┬─────┘
                    ▼
        ┌───────────────────────┐      ┌───────────────────────┐
        │   SQLite Action Log   │◄────►│   CustomTkinter GUI   │
        │  (history.py / .db)   │      │       (app.py)        │
        └───────────────────────┘      └───────────────────────┘
                                        Live Stats, Log & Undo
```

---

## 📁 Project Structure

```text
NeatFlow/
├── app.py                # Dark-mode CustomTkinter desktop GUI (main entry point)
├── watcher.py            # Headless CLI real-time folder watcher
├── organizer.py          # Core sorting engine, chunked SHA-256 hashing & Undo logic
├── history.py            # SQLite persistence layer for action logging & recovery
├── config.json           # Customizable file extension -> category folder mapping
├── requirements.txt      # Python dependencies
└── neatflow_history.db   # Auto-generated local SQLite database
```

---

## 🚀 Getting Started

### Prerequisites

* **Python 3.10+** installed on your system.
* `pip` package manager.

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/NeatFlow.git
   cd NeatFlow
   ```

2. **Create and activate a virtual environment (recommended):**

   * **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   * **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## 💻 Usage

### Desktop GUI (Recommended)

Launch the NeatFlow desktop application:
```bash
python app.py
```
1. Click **Browse...** to select the folder you want to organize (defaults to your `Downloads` folder).
2. Click **Start Organizing** to sort any existing loose files and begin real-time monitoring.
3. Monitor live stats and activity logs directly in the dashboard.
4. Click **Undo Last Move** to revert the last action, or click the **`▾`** dropdown arrow next to it and choose **Undo All Moves...** to restore everything.

### Command-Line Interface (Headless)

Run the lightweight CLI watcher without the GUI:
```bash
# Monitor a specific folder
python watcher.py "./DemoDownloads"

# Or omit the argument to monitor your default Downloads folder
python watcher.py
```
Press `Ctrl+C` in the terminal to stop monitoring.

---

## ⚙ Configuration (`config.json`)

NeatFlow is fully customizable without editing Python code. Open `config.json` to add new extensions or create nested subfolder structures using forward slashes (`/`):

```json
{
  "categories": {
    "Documents": [".pdf", ".docx", ".doc", ".txt", ".pptx", ".xlsx", ".csv", ".md"],
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov"],
    "Audio": [".mp3", ".wav", ".flac", ".aac"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Installers": [".exe", ".msi"],
    "Code/CPP": [".cpp", ".cc", ".cxx", ".hpp", ".hh", ".h"],
    "Code/C": [".c"],
    "Code/Python": [".py", ".ipynb", ".pyw"],
    "Code/Java": [".java", ".jar", ".class"],
    "Code/CSharp": [".cs", ".unity", ".prefab"],
    "Code/Web": [".html", ".htm", ".css", ".js", ".ts", ".jsx", ".tsx", ".json", ".xml"],
    "Code/SQL_and_Data": [".sql", ".db", ".sqlite", ".yaml", ".yml", ".toml"]
  },
  "duplicates_folder": "_Duplicates",
  "others_folder": "Others"
}
```

---

## 🧠 Key Technical Highlights

* **Event-Driven I/O:** Eliminates busy-waiting by subscribing to OS directory notifications via `watchdog`.
* **Memory-Safe Hashing:** Reads files in `8 KB` chunks while generating SHA-256 digests, allowing NeatFlow to hash multi-gigabyte videos or archives without spiking RAM usage.
* **Thread-Safe UI Updates:** Background observer threads dispatch log and counter updates safely to the main Tkinter event loop via `self.after(0, ...)`.
* **Modular Separation of Concerns:** Cleanly decouples configuration (`config.json`), persistence (`history.py`), business logic (`organizer.py`), and presentation (`app.py` / `watcher.py`).

---

## 🗺 Roadmap

- [ ] **Standalone Executable:** Package NeatFlow as a single-click Windows `.exe` via PyInstaller.
- [ ] **In-App Rule Editor:** Add/remove file extensions directly inside the GUI without editing `config.json`.
- [ ] **System Tray Integration:** Minimize to the Windows system tray using `pystray` for background operation.
- [ ] **Safe Duplicate Cleanup:** One-click option to send quarantined duplicates to the Recycle Bin using `send2trash`.
- [ ] **Dry-Run Preview Mode:** Simulate sorting and report reclaimable duplicate space before moving any files.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!
1. Fork the project.
2. Create your feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more information.