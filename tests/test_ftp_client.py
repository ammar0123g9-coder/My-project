"""Integration tests for FTPClient against a real (in-process) FTP server."""

import threading

import pytest
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer

from ftp_client import FTPClient
from generate_samples import create_valid_file

pytestmark = pytest.mark.integration

USER = "trials"
PASSWORD = "trials"


@pytest.fixture
def ftp_server(tmp_path):
    """Start a throwaway FTP server serving *tmp_path* on a random free port."""
    remote_dir = tmp_path / "remote"
    remote_dir.mkdir()

    authorizer = DummyAuthorizer()
    authorizer.add_user(USER, PASSWORD, str(remote_dir), perm="elradfmw")
    handler = FTPHandler
    handler.authorizer = authorizer

    server = FTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.address[1], remote_dir
    finally:
        server.close_all()
        thread.join(timeout=5)


@pytest.fixture
def client(ftp_server):
    port, _ = ftp_server
    ftp = FTPClient(host="127.0.0.1", user=USER, passwd=PASSWORD, port=port)
    ftp.connect()
    yield ftp
    ftp.close()


def test_list_med_files_ignores_unrelated_names(ftp_server, client):
    _, remote_dir = ftp_server
    create_valid_file(remote_dir / "MED_DATA_20230603140104.csv")
    create_valid_file(remote_dir / "BADNAME_20230101.csv")
    (remote_dir / "notes.txt").write_text("ignore me", encoding="utf-8")

    assert client.list_med_files() == ["MED_DATA_20230603140104.csv"]


def test_download_file_round_trip(ftp_server, client, tmp_path):
    _, remote_dir = ftp_server
    remote_file = remote_dir / "MED_DATA_20230603140104.csv"
    create_valid_file(remote_file)

    local = client.download_file(remote_file.name, tmp_path / "downloads")

    assert local.read_bytes() == remote_file.read_bytes()


def test_upload_file_round_trip(ftp_server, client, tmp_path):
    _, remote_dir = ftp_server
    local_file = tmp_path / "MED_DATA_20230603140107.csv"
    create_valid_file(local_file)

    client.upload_file(local_file)

    assert (remote_dir / local_file.name).read_bytes() == local_file.read_bytes()
