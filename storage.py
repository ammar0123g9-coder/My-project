import hashlib
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional


class FileStore:
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        hash TEXT UNIQUE,
        time TEXT
    );
    CREATE TABLE IF NOT EXISTS log_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        hash TEXT,
        issues TEXT,
        id_key TEXT,
        time TEXT
    );
    """

    def __init__(self, db_file: str = "meddata.db", archive_dir: str = "archive"):
        self.db_file = Path(db_file)
        self.archive_dir = Path(archive_dir)
        self.conn = sqlite3.connect(str(self.db_file))
        self.conn.executescript(self.SCHEMA)
        self.conn.commit()
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def get_hash(self, file_path: Path) -> str:
        hasher = hashlib.md5()
        with file_path.open("rb") as file:
            for chunk in iter(lambda: file.read(8192), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def check_hash(self, hash_val: str) -> bool:
        cursor = self.conn.execute("SELECT 1 FROM records WHERE hash = ?", (hash_val,))
        return cursor.fetchone() is not None

    def save_record(self, name: str, hash_val: str):
        self.conn.execute("INSERT OR IGNORE INTO records (name, hash, time) VALUES (?, ?, datetime('now'))", (name, hash_val))
        self.conn.commit()

    def archive_data(self, source_path: Path) -> Path:
        time_str = datetime.utcnow().strftime("%Y/%m/%d/%H%M%S")
        dest_folder = self.archive_dir.joinpath(*time_str.split("/"))
        dest_folder.mkdir(parents=True, exist_ok=True)
        dest_path = dest_folder / source_path.name
        shutil.copy2(source_path, dest_path)
        hash_val = self.get_hash(dest_path)
        self.save_record(dest_path.name, hash_val)
        return dest_path

    def record_error(self, source_path: Path, issues: list, id_key: Optional[str] = None):
        hash_val = self.get_hash(source_path) if source_path.exists() else None
        issue_text = "\n".join(issues)
        self.conn.execute("INSERT INTO log_entries (name, hash, issues, id_key, time) VALUES (?, ?, ?, ?, datetime('now'))", (source_path.name, hash_val, issue_text, id_key))
        self.conn.commit()
        log_path = source_path.with_suffix(".log")
        with log_path.open("w", encoding="utf-8") as f:
            f.write(f"GUID: {id_key or 'N/A'}\nIssues:\n")
            for issue in issues:
                f.write(f"- {issue}\n")
        return log_path