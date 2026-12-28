<div align="center">

# NeatFlow

**Real-Time Automated File Organizer & SHA-256 Duplicate Detector**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-CustomTkinter-1F2937)](https://github.com/TomSchimansky/CustomTkinter)
[![Filesystem](https://img.shields.io/badge/Engine-Watchdog-2E7D32)](https://github.com/gorakhargosh/watchdog)
[![Database](https://img.shields.io/badge/Storage-SQLite3-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)]()
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](#license)

*Eliminate digital clutter automatically using OS-level filesystem events, priority-based keyword & extension sorting, chunked cryptographic hashing, SQLite audit trails, custom destination routing, CSV reporting, and a modern dark-mode desktop interface.*

[Key Features](#key-features) • [Architecture](#architecture--how-it-works) • [Installation](#installation) • [Usage Guide](#usage-guide) • [Configuration](#configuration-configjson) • [Database Schema](#database-schema-sqlite) • [Roadmap](#roadmap)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Key Features](#key-features)
- [Architecture & How It Works](#architecture--how-it-works)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage Guide](#usage-guide)
- [Configuration (`config.json`)](#configuration-configjson)
- [Database Schema (SQLite)](#database-schema-sqlite)
- [Safety & Edge-Case Handling](#safety--edge-case-handling)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

**NeatFlow** is a cross-layer desktop utility built in Python that monitors high-churn directories (such as `Downloads`, `Desktop`, or project drop folders) in real time. Rather than relying on expensive polling loops or manual sorting scripts, NeatFlow hooks directly into the operating system's filesystem event queue via `watchdog`, classifies incoming files using a **priority-based rule engine** (whole-word **filename keyword matching** first, followed by customizable nested folder hierarchies like `Code/CPP`, `Code/Python`, `Documents/PDFs`, and `Documents/Word`) or user-defined **default destination paths** (such as `C:\Users\<You>\Documents`), detects exact duplicates regardless of filename using **SHA-256 cryptographic hashing**, and records every action in a local **SQLite** database so users can safely revert a single move, roll back an entire batch, or export a complete audit report to **CSV**.

NeatFlow ships with both:

1. **A Dark-Mode Desktop GUI (`app.py`)** designed for non-programmers, featuring a collapsible hamburger sidebar (`☰`), live metrics, real-time logs, a split-button Undo menu, a tabbed **Settings** view (**Extensions**, **Destination Paths**, and **Keywords**), and one-click CSV history export.
2. **A Lightweight Headless CLI (`watcher.py`)** for developers who want to run NeatFlow silently in a terminal or background shell.

---

## Problem Statement

Modern users, students, and developers regularly accumulate hundreds of unsorted files—PDFs, lecture slides, installers, screenshots, archives, and source code snippets—inside a single directory like `Downloads`. This causes three recurring problems:

1. **Manual Overhead & Clutter:** Finding specific files becomes slow and error-prone, especially when generic `.pdf` or `.docx` files (resumes, invoices, syllabi, lab manuals) all land in the same bucket.
2. **Wasted Disk Space:** Browsers silently save duplicate copies (`report.pdf`, `report (1).pdf`, `report_final.pdf`), wasting storage without alerting the user.
3. **Unsafe Automation Scripts:** Basic file-moving scripts lack undo capability, accidentally overwrite files with colliding names, lock up on partial browser downloads (`.crdownload`, `.part`), or require editing source code to add new file types, keywords, and destination folders.

NeatFlow solves all three problems safely, locally, and with zero cloud dependency.

---

## Key Features

### Real-Time Event-Driven Engine

- **Zero-Polling Monitoring:** Uses `watchdog` (`ReadDirectoryChangesW` on Windows) to react instantaneously when files are created or renamed.
- **Browser Download Awareness:** Listens to both `on_created` and `on_moved` events while ignoring temporary extensions (`.crdownload`, `.part`, `.tmp`), ensuring files are only processed once a download completes.

### Priority-Based Keyword & Extension Sorting

- **Keyword Match First (Whole-Word Tokenization):** Before checking file extensions, NeatFlow scans the normalized filename against `keyword_rules` using **regex word-boundary & token matching** (`re.sub` + `\b`), treating underscores, hyphens, and brackets as separators.
- **No False-Positive Substrings:** Prevents collisions like `"lab"` matching `"syllabus"` or `"report"` matching `"battery-report"` when a more specific phrase rule is defined first.
- **Smart Extension Fallback:** If no keyword matches, the file falls back to its extension category in `config.json`.

### Cryptographic Duplicate Detection

- **Content-Based Matching:** Computes **SHA-256** hashes using **8 KB chunked streaming** (`hashlib.sha256`), keeping memory usage constant even on multi-gigabyte videos or ISO files.
- **Recursive Pre-Indexing:** On startup, scans all managed subfolders, keyword-rule targets, and any configured custom destination paths recursively (`rglob("*")`) so newly downloaded duplicates are caught even if the original file was sorted weeks ago.
- **Safe Quarantine:** Duplicates are moved to `_Duplicates/` rather than permanently deleted, preserving data integrity while tracking total wasted disk space.

### Nested Sorting & Custom Destination Paths

- Ships with dedicated nested subfolders for **both** programming languages (`Code/CPP`, `Code/C`, `Code/Python`, `Code/Java`, `Code/CSharp`, `Code/Web`, `Code/SQL_and_Data`) and documents (`Documents/PDFs`, `Documents/Word`, `Documents/Spreadsheets`, `Documents/Presentations`, `Documents/Text`), alongside general categories (`Images`, `Videos`, `Audio`, `Archives`, `Installers`).
- Supports arbitrary nested custom paths (e.g., `College/Notes`, `College/GATE`, `Code/Rust`).
- **Per-Category Custom Destination Paths:** Override where any built-in or custom category saves files via **Settings → Destination Paths** (for example, routing `Documents/PDFs` directly to `C:\Users\<You>\Documents` instead of creating a subfolder inside `Downloads`).

### SQLite Persistence, Split-Button Undo & CSV Export

- **Full Audit Trail:** Every `MOVED` and `DUPLICATE` operation is committed to `neatflow_history.db` with timestamp, original path, destination path, SHA-256 hash, file size, and undo state.
- **Split-Button Rollback:** Click **Undo Last Move** for a single-step revert, or click the **`▾`** dropdown arrow to trigger **Undo All Moves...** (protected by a confirmation dialog). Works seamlessly even across drives and custom destination folders.
- **Persistent Across Restarts:** Because state lives in SQLite rather than RAM, you can close NeatFlow, reopen it the next day, and still undo previous moves.
- **One-Click CSV Audit Export:** Export the entire `neatflow_history.db` action table from the sidebar (`☰` → **Export History (CSV)**) into a clean, timestamped, Excel-ready `.csv` file.

### Modern Dark-Mode Desktop UI

- **Collapsible Hamburger Sidebar (`☰`):** Switch smoothly between the **Dashboard**, **Settings**, and **Export History (CSV)** actions.
- **Live Activity & Metrics:** Real-time cards displaying **Files Sorted**, **Duplicates Caught**, and **Duplicate Size (MB)** alongside a timestamped console log.
- **Tabbed Settings Manager:**
  - **Extensions Tab:** Create or delete custom categories and add/remove file extensions directly inside the UI. Changes save immediately to `config.json` and hot-reload into the active watcher thread without requiring a restart.
  - **Destination Paths Tab:** Assign custom default folders to any built-in or newly created custom category with **Browse...**, or click **Reset** to return to the default subfolder inside the watched directory.
  - **Keywords Tab:** Add or remove filename keyword routing rules (e.g., `"resume" → Documents/Resumes`, `"syllabus" → College/Notes`) live from the interface.

---

## Architecture & How It Works

NeatFlow separates concerns across four modular components so that file I/O, database persistence, OS event observation, and GUI rendering remain decoupled and maintainable:

```text
┌─────────────────────────────────────────────────────────────────┐
│                    Presentation Layer                           │
│   app.py (CustomTkinter GUI)   OR   watcher.py (Headless CLI)   │
│   • Main UI Thread                  • Terminal Stdout           │
│   • Thread-safe self.after(0, ...)                              │
│   • Sidebar Navigation, Tabbed Settings & CSV Export Dialog     │
└───────────────────────────────┬─────────────────────────────────┘
                                │ callbacks / commands
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                 Event Layer (Background Thread)                 │
│                watchdog Observer + EventHandler                 │
│   • on_created() / on_moved()                                   │
│   • Filters out directories & temp extensions (.crdownload)     │
└───────────────────────────────┬─────────────────────────────────┘
                                │ process_file(path)
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Core Engine (organizer.py)                  │
│   1. Cooldown check (ignores recently undone files for 3s)      │
│   2. Chunked SHA-256 hash computation (8 KB buffers)            │
│   3. Duplicate check against in-memory hash index               │
│   4. Priority routing: Keyword (whole-word regex) -> Extension  │
│   5. Custom path override lookup via config.json                │
│   6. Collision-safe atomic move via shutil.move()               │
└───────────────────┬───────────────────────────┬─────────────────┘
                    │                           │
                    ▼                           ▼
┌──────────────────────────────┐  ┌───────────────────────────────┐
│   Persistence (history.py)   │  │     Rules (config.json)       │
│   • SQLite3 database         │  │   • keyword_rules (priority)  │
│   • Log, query & rollback    │  │   • categories -> [exts]      │
│   • CSV audit report export  │  │   • category_paths overrides  │
└──────────────────────────────┘  └───────────────────────────────┘
```

### Processing Lifecycle (When a File Arrives)

1. **Event Trigger:** `watchdog` detects a new file or a completed browser rename in the target directory.
2. **Guard Checks:** Skips directories, temporary extensions, files inside subfolders, and any file path marked as *recently undone* within the last 3 seconds.
3. **Lock Release Delay:** Pauses briefly (`0.5s`) so Windows or browsers release write locks before reading.
4. **Hashing:** Streams the file in 8 KB chunks to generate its SHA-256 digest.
5. **Routing Decision:**
   - If the hash **exists** in `seen_hashes`, the file is moved to `_Duplicates/` with collision-safe renaming (e.g., `file (1).pdf`).
   - Otherwise, NeatFlow checks **keyword rules first** using whole-word regex tokenization. If no keyword matches, it falls back to the file's lowercase extension in `categories`.
   - If a custom destination path exists in `category_paths`, the file routes there; otherwise, it routes to `target_dir / category`. Missing parent directories are created (`parents=True`), the file is moved, and its hash is indexed.
6. **Commit & Emit:** The action is written to `neatflow_history.db`, and a callback updates the UI log and stat cards on the main thread.

---

## Tech Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Language** | Python 3.10+ | Core application runtime |
| **GUI Framework** | `CustomTkinter` | Modern dark-mode desktop interface |
| **Filesystem Monitor** | `watchdog` | Cross-platform, event-driven directory watching |
| **Pattern Matching** | `re` (stdlib) | Whole-word regex tokenization for keyword routing |
| **Hashing** | `hashlib` (stdlib) | Chunked SHA-256 cryptographic fingerprinting |
| **Database** | `sqlite3` (stdlib) | Persistent action history and rollback state |
| **Reporting / Export** | `csv` (stdlib) | Exporting SQLite audit logs to Excel-ready CSV |
| **File Operations** | `pathlib`, `shutil` (stdlib) | Safe path resolution, nested mkdir, and moving |
| **Configuration** | `json` (stdlib) | Human-readable, hot-reloadable rule and path storage |

---

## Project Structure

```text
NeatFlow/
├── app.py               # Dark-mode CustomTkinter GUI (Dashboard, Sidebar, Tabbed Settings, CSV Export)
├── organizer.py         # FileOrganizer engine, regex keyword & extension routing, SHA-256 deduplication & undo
├── history.py           # ActionHistory SQLite persistence & CSV export wrapper
├── watcher.py           # Optional standalone CLI entry point
├── config.json          # Keyword rules, category-to-extension rules, custom paths & reserved folder names
├── requirements.txt     # External Python dependencies
├── neatflow_history.db  # Auto-generated SQLite audit database (created on first run)
└── README.md            # Project documentation
```

---

## Prerequisites

- **Python:** Version `3.10` or higher (uses modern union type hints like `Observer | None`).
- **OS:** Windows 10 / 11 recommended (also compatible with Linux/macOS with standard Python `tkinter` support).
- **PowerShell** or **Command Prompt** (for virtual environment setup).

---

## Installation

1. **Clone the repository**
   ```powershell
   git clone https://github.com/<your-username>/NeatFlow.git
   cd NeatFlow
   ```

2. **Create and activate a virtual environment**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once.)*

3. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

   Contents of `requirements.txt`:
   ```text
   watchdog
   customtkinter
   ```

---

## Usage Guide

### 1. Desktop GUI Mode (Recommended)

Start the desktop application:
```powershell
python app.py
```

- **Selecting a Folder:** Click **Browse...** to choose any directory (defaults to your `Downloads` folder).
- **Start / Stop Organizing:** Click **Start Organizing** to sort any existing loose files immediately and begin live monitoring. The status indicator in the top bar switches from `● Idle` to `● Watching Live`.
- **Undo Actions:**
  - Click **Undo Last Move** to restore the most recent file to its original location.
  - Click the **`▾`** arrow beside it and choose **Undo All Moves...** to restore every pending file after confirming the prompt.
- **Managing Categories & Extensions:**
  - Click the **`☰`** hamburger icon in the top-left corner to open the sidebar, then select **Settings → Extensions**.
  - **Add Category:** Enter a name (flat like `Music` or nested like `College/Notes`) and click **+ Add Category**.
  - **Delete Category:** Select a category from the dropdown and click **Delete Selected** (removes the rule and any assigned custom path from `config.json` without deleting files already on disk).
  - **Add / Remove Extensions:** Select a category, type an extension (e.g., `.pkt` or `rust`), and press `Enter` or click **+ Add Extension**. Existing extensions appear as cards with a **Remove** button.
- **Setting Custom Default Destination Paths:**
  - Open **Settings → Destination Paths**.
  - Every built-in and custom category appears with its current target path (defaults to `(Default subfolder in watched folder)`).
  - Click **Browse...** beside any category (e.g., `Documents/PDFs` → `C:\Users\<You>\Documents`) to route matching files directly there.
  - Click **Reset** to revert a category back to creating a subfolder inside the watched directory.
- **Managing Keyword Rules:**
  - Open **Settings → Keywords**.
  - Enter a keyword or phrase (e.g., `gate`, `invoice`, `battery report`) and a target category (e.g., `College/GATE`, `Documents/Finance`), then press `Enter` or click **+ Add Rule**.
  - Keyword rules take priority over extension matching and use whole-word matching so short keywords never trigger unintended substring matches.
- **Exporting History to CSV:**
  - Open the **`☰`** sidebar and click **Export History (CSV)**.
  - Choose a destination path (defaults to `neatflow_history_YYYYMMDD_HHMMSS.csv`). The exported file opens cleanly in Microsoft Excel, Google Sheets, or any spreadsheet viewer.

### 2. Headless CLI Mode

For lightweight terminal usage without a GUI:
```powershell
python watcher.py "E:\Path\To\TestFolder"
```
If no path argument is supplied, it defaults to your user `Downloads` folder. Press `Ctrl+C` to stop monitoring cleanly.

---

## Configuration (`config.json`)

NeatFlow reads and writes all keyword rules, extension mappings, and custom destination overrides to `config.json`. You can edit this file directly or manage it through the **Settings** tabs in the UI:

```json
{
  "keyword_rules": {
    "battery report": "Others",
    "resume": "Documents/Resumes",
    "cv": "Documents/Resumes",
    "cover_letter": "Documents/Resumes",
    "offer_letter": "Documents/Career",
    "certificate": "Documents/Certificates",
    "invoice": "Documents/Finance",
    "receipt": "Documents/Finance",
    "bill": "Documents/Finance",
    "statement": "Documents/Finance",
    "assignment": "College/Assignments",
    "homework": "College/Assignments",
    "lab": "College/Labs",
    "practical": "College/Labs",
    "syllabus": "College/Notes",
    "lecture": "College/Notes",
    "notes": "College/Notes",
    "question_paper": "College/Exams",
    "pyq": "College/Exams",
    "gate": "College/GATE",
    "nptel": "College/GATE",
    "report": "College/Projects",
    "abstract": "College/Projects",
    "srs": "College/Projects",
    "presentation": "College/Presentations",
    "dataset": "Code/Datasets",
    "backup": "Archives/Backups",
    "screenshot": "Images/Screenshots"
  },
  "categories": {
    "Documents/PDFs": [".pdf"],
    "Documents/Word": [".docx", ".doc", ".rtf", ".odt"],
    "Documents/Spreadsheets": [".xlsx", ".xls", ".csv", ".ods"],
    "Documents/Presentations": [".pptx", ".ppt", ".odp"],
    "Documents/Text": [".txt", ".md"],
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
  "category_paths": {},
  "duplicates_folder": "_Duplicates",
  "others_folder": "Others"
}
```

| Key | Description |
| :--- | :--- |
| `keyword_rules` | Highest-priority mapping of filename keywords/phrases to target folders (matched as whole words, case-insensitive, in order). |
| `categories` | Fallback mapping of target folder paths (supports `/` for nested folders) to lists of lowercase file extensions. |
| `category_paths` | Optional mapping of category names to absolute custom destination directories (overrides the default subfolder). |
| `duplicates_folder` | Quarantine folder where exact SHA-256 duplicates are moved. |
| `others_folder` | Fallback folder for files matching neither a keyword rule nor a configured extension. |

---

## Database Schema (SQLite)

NeatFlow automatically creates `neatflow_history.db` on first launch with the following `actions` table:

```sql
CREATE TABLE IF NOT EXISTS actions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp     TEXT    NOT NULL,
    status        TEXT    NOT NULL,   -- 'MOVED' or 'DUPLICATE'
    original_path TEXT    NOT NULL,   -- Absolute path before moving
    new_path      TEXT    NOT NULL,   -- Absolute path after moving
    sha256_hash   TEXT    NOT NULL,   -- 64-char hex digest
    size_bytes    INTEGER NOT NULL,   -- File size at time of processing
    undone        INTEGER DEFAULT 0   -- 0 = active, 1 = reverted
);
```

When exported to CSV via **Export History (CSV)**, the columns are formatted as:
`ID, Timestamp, Status, Original Path, New Path, SHA-256 Hash, Size (Bytes), Undone`

---

## Safety & Edge-Case Handling

- **Collision-Safe Renaming:** If `notes.pdf` already exists in `Documents/PDFs/` (or a custom destination folder), NeatFlow automatically renames the incoming file to `notes (1).pdf` instead of overwriting it.
- **Whole-Word Keyword Matching:** Normalizes separators (`_`, `-`, `.`, `(`, `)`) and enforces regex word boundaries so short keywords like `"lab"` never accidentally match `"syllabus"`.
- **Race-Condition Protection:** Wraps `shutil.move()` in a `try...except FileNotFoundError` guard so duplicate filesystem events fired simultaneously during startup or live watching safely exit without crashing the UI callback.
- **Undo Re-Sort Loop Prevention:** When a file is undone and moved back to the watched folder, NeatFlow registers its path in `recently_undone` with a 3-second cooldown so `watchdog` does not immediately re-sort it.
- **File Lock Protection:** Catches `PermissionError` gracefully if a file is currently open in another program (e.g., Word or an installer) and logs a `[SKIP]` message instead of crashing.
- **Thread-Safe UI Updates:** Background `watchdog` events never mutate `tkinter` widgets directly; all updates are marshaled to the main GUI thread via `self.after(0, update)`.
- **Invalid Windows Characters:** The custom category and keyword rule creators validate input against reserved characters (`: * ? " < > |`) before writing to `config.json`.

---

## Troubleshooting

| Issue | Likely Cause & Fix |
| :--- | :--- |
| `ModuleNotFoundError: No module named 'customtkinter'` | Make sure your virtual environment is activated (`.venv\Scripts\Activate.ps1`) and run `pip install -r requirements.txt`. |
| PowerShell says running scripts is disabled | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` and re-activate `.venv`. |
| File shows `[SKIP] File still in use` | Close the program currently holding the file open (browser, editor, or antivirus scan) and try again. |
| Newly added extension isn't sorting | Ensure there are no spaces in the extension and that it isn't already assigned to another category. |
| Keyword rule matches the wrong folder | Place more specific phrase rules (e.g., `"battery report"`) *above* generic single-word rules (e.g., `"report"`) in `config.json`. |
| CSV export saves 0 rows | Ensure at least one file has been processed (sorted or quarantined) before exporting history. |

---

## Roadmap

- [x] Real-time directory monitoring with `watchdog`
- [x] Chunked SHA-256 duplicate detection and quarantine
- [x] Nested programming-language & document category sorting (`Code/*`, `Documents/*`)
- [x] SQLite action history and persistent Undo Last Move / Undo All split button
- [x] Dark-mode `CustomTkinter` GUI with collapsible hamburger sidebar
- [x] Dynamic Custom Category & Extension Manager with live config hot-reload
- [x] Export SQLite audit history to Excel-ready CSV
- [x] Custom per-category default destination paths (`Settings → Destination Paths`)
- [x] Priority-based Keyword Sorting with whole-word regex matching (`Settings → Keywords`)
- [ ] Dry-Run (Preview Sort) mode before moving files
- [ ] Duplicate Cleanup Manager with safe Recycle Bin deletion (`send2trash`)
- [ ] System tray minimization (`pystray`) and Windows toast notifications
- [ ] Standalone `.exe` executable build via PyInstaller

---

## Contributing

Contributions, bug reports, and feature ideas are welcome!

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push to the branch: `git push origin feature/your-feature-name`
5. Open a Pull Request.

---

## License

This project is licensed under the **MIT License** — feel free to use, modify, and distribute it for personal, academic, or open-source projects.