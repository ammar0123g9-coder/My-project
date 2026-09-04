"""Tests for the archive / de-duplication store and the error-log singleton."""

import pytest

from error_logger import LogHandler
from generate_samples import create_valid_file
from storage import FileStore


@pytest.fixture
def store(tmp_path):
    return FileStore(
        db_file=str(tmp_path / "meddata.db"), archive_dir=str(tmp_path / "archive")
    )


@pytest.fixture(autouse=True)
def reset_singleton():
    LogHandler._instance = None
    yield
    LogHandler._instance = None


def test_hash_is_stable_and_content_based(tmp_path, store):
    a = tmp_path / "MED_DATA_20230603140104.csv"
    b = tmp_path / "MED_DATA_20230603140107.csv"
    create_valid_file(a)
    b.write_bytes(a.read_bytes())

    assert store.get_hash(a) == store.get_hash(b)


def test_archive_uses_date_time_hierarchy_and_records_the_file(tmp_path, store):
    source = tmp_path / "MED_DATA_20230603140104.csv"
    create_valid_file(source)

    archived = store.archive_data(source)

    assert archived.exists()
    assert archived.name == source.name
    # archive/YYYY/MM/DD/HHMMSS/<file>
    assert len(archived.relative_to(store.archive_dir).parts) == 5
    assert store.check_hash(store.get_hash(source)) is True


def test_same_data_set_is_never_archived_twice(tmp_path, store):
    source = tmp_path / "MED_DATA_20230603140104.csv"
    create_valid_file(source)
    digest = store.get_hash(source)

    assert store.check_hash(digest) is False
    store.archive_data(source)
    assert store.check_hash(digest) is True


def test_record_error_writes_a_log_file_and_a_db_row(tmp_path, store):
    source = tmp_path / "MED_DATA_20230603140106.csv"
    create_valid_file(source)

    log_path = store.record_error(source, ["duplicate batch_id '55'"], "GUID-123")

    assert log_path.exists()
    assert "GUID-123" in log_path.read_text(encoding="utf-8")
    rows = store.conn.execute("SELECT name, id_key FROM log_entries").fetchall()
    assert rows == [(source.name, "GUID-123")]


def test_log_handler_is_a_singleton(store):
    assert LogHandler(store) is LogHandler(store)


def test_log_handler_falls_back_to_a_local_id_without_the_api(tmp_path, store):
    source = tmp_path / "MED_DATA_20230603140106.csv"
    create_valid_file(source)

    identifier = LogHandler(store).log_entry(source, ["Zero-byte file"], use_api=False)

    assert identifier == f"LOCAL-{source.name}"


def test_log_handler_uses_the_uuid_api_when_asked(monkeypatch, tmp_path, store):
    source = tmp_path / "MED_DATA_20230603140106.csv"
    create_valid_file(source)

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return ["3f9a1c52-2c1f-4a2e-9a3b-1f2d3c4b5a6e"]

    monkeypatch.setattr(
        "error_logger.requests.get", lambda *args, **kwargs: FakeResponse()
    )

    identifier = LogHandler(store).log_entry(source, ["Zero-byte file"], use_api=True)

    assert identifier == "3f9a1c52-2c1f-4a2e-9a3b-1f2d3c4b5a6e"
