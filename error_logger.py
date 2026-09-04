import threading
from pathlib import Path
from typing import List, Optional

import requests


class LogHandler:
    _instance = None
    _lock = threading.Lock()
    ENDPOINT = "https://www.uuidtools.com/api/generate/v1"

    def __new__(cls, store):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance.store = store
            return cls._instance

    def log_entry(self, file_path: Path, issues: List[str], use_api: bool = False) -> str:
        identifier: Optional[str] = None
        if use_api:
            try:
                response = requests.get(self.ENDPOINT, timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list) and data:
                        identifier = data[0]
            except Exception:
                identifier = None
        self.store.record_error(file_path, issues, identifier)
        return identifier or f"LOCAL-{file_path.name}"
