import sqlite3
import csv
from datetime import datetime
from pathlib import Path
from typing import Optional


class ActionHistory:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    status TEXT NOT NULL,
                    original_path TEXT NOT NULL,
                    new_path TEXT NOT NULL,
                    sha256_hash TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    undone INTEGER DEFAULT 0
                )
                """
            )
            conn.commit()

    def log_action(
        self,
        status: str,
        original_path: Path,
        new_path: Path,
        sha256_hash: str,
        size_bytes: int,
    ) -> None:
        timestamp = datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO actions (timestamp, status, original_path, new_path, sha256_hash, size_bytes, undone)
                VALUES (?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    timestamp,
                    status,
                    str(original_path),
                    str(new_path),
                    sha256_hash,
                    size_bytes,
                ),
            )
            conn.commit()

    def get_last_action(self) -> Optional[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                """
                SELECT * FROM actions
                WHERE undone = 0
                ORDER BY id DESC
                LIMIT 1
                """
            ).fetchone()
            return dict(row) if row else None

    def mark_undone(self, action_id: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE actions SET undone = 1 WHERE id = ?", (action_id,)
            )
            conn.commit()

    def get_all_pending_actions(self) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT * FROM actions
                WHERE undone = 0
                ORDER BY id DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def export_to_csv(self, output_path: Path) -> int:
        """Exports the entire action history table to a CSV file. Returns row count."""
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT id, timestamp, status, original_path, new_path, sha256_hash, size_bytes, undone
                FROM actions
                ORDER BY id DESC
                """
            ).fetchall()

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "ID",
                "Timestamp",
                "Status",
                "Original Path",
                "New Path",
                "SHA-256 Hash",
                "Size (Bytes)",
                "Undone",
            ])
            for row in rows:
                writer.writerow([
                    row["id"],
                    row["timestamp"],
                    row["status"],
                    row["original_path"],
                    row["new_path"],
                    row["sha256_hash"],
                    row["size_bytes"],
                    "Yes" if row["undone"] else "No",
                ])

        return len(rows)