# NeatFlow: Real-Time Automated File Organizer & Duplicate Detector

**NeatFlow** is a lightweight Python utility that monitors target directories (such as `Downloads`) in real time, automatically sorting incoming files into organized categories—including language-specific subfolders for code—and quarantining exact duplicate files using SHA-256 cryptographic hashing.

---

## Key Features

- **Real-Time Folder Monitoring:** Uses `watchdog` to detect newly created or completed downloads (including browser `.crdownload`/`.part` renames) immediately without manual intervention.
- **Rule-Based Nested Sorting:** Automatically organizes files based on customizable extension rules in `config.json`, supporting nested subdirectories for programming languages (e.g., `Code/CPP`, `Code/Python`, `Code/CSharp`).
- **SHA-256 Duplicate Detection:** Computes content-based SHA-256 hashes to catch exact duplicates—even if renamed—and moves them into a `_Duplicates` folder while indexing existing sorted files recursively.
- **Collision-Safe File Handling:** Prevents overwriting by automatically appending counters (e.g., `file (1).pdf`) when different files share the same name.
- **Initial Cleanup Sweep:** Sorts any loose files already sitting in the target directory upon startup.

---

## Real-World Uses

- **Decluttering `Downloads` & Desktop Folders:** Keeps busy directories automatically organized across documents, media, archives, installers, and source code.
- **Saving Disk Space:** Quickly isolates redundant downloads (e.g., `Assignment.pdf` and `Assignment (1).pdf`) so they can be safely reviewed and deleted.
- **Developer Workspace Hygiene:** Separates downloaded or exported code files by language (`C++`, `C`, `Python`, `Java`, `C#`, `Web`, `SQL_and_Data`) instead of mixing everything in one folder.
- **Automated Backup/Staging Prep:** Runs quietly in the background to keep shared or temporary project folders structured before archiving.

---

## Project Structure

```text
NeatFlow/
├── config.json         # Customizable extension-to-folder sorting rules
├── organizer.py        # Core SHA-256 hashing, duplicate indexing, and move logic
├── watcher.py          # Real-time watchdog listener (main entry point)
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation