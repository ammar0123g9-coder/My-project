import ftplib
from pathlib import Path
import re
from typing import List

class FTPHandler:
    REGEX = re.compile(r"^MED_DATA_\d{14}\.csv$")

    def __init__(self, server: str, username: str = "", password: str = "", port: int = 21, directory: str = "/"):
        self.server = server
        self.username = username
        self.password = password
        self.port = port
        self.directory = directory
        self.ftp_conn = None

    def establish_connection(self):
        self.ftp_conn = ftplib.FTP()
        self.ftp_conn.connect(self.server, self.port, timeout=10)
        self.ftp_conn.login(self.username, self.password)
        if self.directory:
            self.ftp_conn.cwd(self.directory)

    def get_file_list(self) -> List[str]:
        file_list = self.ftp_conn.nlst()
        return [n for n in file_list if self.REGEX.match(n)]

    def retrieve_file(self, file_name: str, local_path: Path) -> Path:
        local_path.mkdir(parents=True, exist_ok=True)
        target_file = local_path / file_name
        with target_file.open("wb") as f:
            self.ftp_conn.retrbinary(f"RETR {file_name}", f.write)
        return target_file

    def end_connection(self):
        if self.ftp_conn:
            try:
                self.ftp_conn.quit()
            except Exception:
                self.ftp_conn.close()