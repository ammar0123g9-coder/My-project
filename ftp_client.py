# meddata/ftp_client.py
import ftplib
from pathlib import Path
import re
from typing import List

MED_RE = re.compile(r"^MED_DATA_\d{14}\.csv$")

class FTPClient:
    def __init__(self, host: str, user: str, passwd: str, port: int = 21, remote_dir: str = "/"):
        self.host = host          # NOT hardcoded
        self.user = user
        self.passwd = passwd
        self.port = port          # must be int, not "21"
        self.remote_dir = remote_dir
        self.ftp = None

        self.host = host              # FIXED
        self.user = user
        self.passwd = passwd
        self.port = port              # FIXED (int)
        self.remote_dir = remote_dir
        self.ftp = None

    def connect(self):
        self.ftp = ftplib.FTP()
        self.ftp.connect(self.host, self.port, timeout=10)
        self.ftp.login(self.user, self.passwd)
        if self.remote_dir:
            self.ftp.cwd(self.remote_dir)

    def list_med_files(self) -> List[str]:
        names = self.ftp.nlst()
        return [n for n in names if MED_RE.match(n)]

    def download_file(self, remote_filename: str, local_dir: Path) -> Path:
        local_dir.mkdir(parents=True, exist_ok=True)
        local_path = local_dir / remote_filename
        with local_path.open("wb") as f:
            self.ftp.retrbinary(f"RETR {remote_filename}", f.write)
        return local_path

    def upload_file(self, local_path: Path):
        with local_path.open("rb") as f:
            self.ftp.storbinary(f"STOR {local_path.name}", f)

    def close(self):
        if self.ftp:
            try:
                self.ftp.quit()
            except Exception:
                self.ftp.close()
ftp = FTPClient(
    host="localhost",
    user="Ammar",
    passwd="ftp123",
    port=21,
    remote_dir="/"
)
