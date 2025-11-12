# meddata/ftp_client.py
import ftplib
from pathlib import Path
import tempfile
import re
from typing import List

MED_RE = re.compile(r"^MED_DATA_\d{14}\.csv$")

class FTPClient:
    def __init__(self, host: str, user: str = "", passwd: str = "", port: int = 21, remote_dir: str = "/"):
        self.host = host
        self.user = user
        self.passwd = passwd
        self.port = port
        self.remote_dir = remote_dir
        self.ftp = None

    def connect(self):
        self.ftp = ftplib.FTP()
        self.ftp.connect(self.host, self.port, timeout=10)
        self.ftp.login(self.user, self.passwd)
        if self.remote_dir:
            self.ftp.cwd(self.remote_dir)

    def list_med_files(self) -> List[str]:
        """Return list of filenames matching MED_DATA_* on the remote folder"""
        names = self.ftp.nlst()
        return [n for n in names if MED_RE.match(n)]

    def download_file(self, remote_filename: str, local_dir: Path) -> Path:
        local_dir.mkdir(parents=True, exist_ok=True)
        local_path = local_dir / remote_filename
        with local_path.open("wb") as f:
            self.ftp.retrbinary(f"RETR {remote_filename}", f.write)
        return local_path

    def close(self):
        if self.ftp:
            try:
                self.ftp.quit()
            except Exception:
                self.ftp.close()

# Usage flow (from CLI):
# ftp = FTPClient(host, user, passwd, remote_dir)
# ftp.connect()
# files = ftp.list_med_files()
# for fn in files: ftp.download_file(fn, Path("tmp"))
# ftp.close()
