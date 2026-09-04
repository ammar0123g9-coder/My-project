"""End-to-end tests for the non-interactive CLI commands used by the pipeline."""

import pytest

import cli
from error_logger import LogHandler


@pytest.fixture(autouse=True)
def isolated_workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    LogHandler._instance = None
    yield
    LogHandler._instance = None


def test_self_test_command_passes(capsys):
    assert cli.main(["self-test"]) == 0
    assert "Smoke test OK" in capsys.readouterr().out


def test_pipeline_archives_valid_and_rejects_invalid(tmp_path, capsys):
    cli.generate_sample_files()

    failures = cli.run_pipeline()
    out = capsys.readouterr().out

    # 1 valid, 1 zero-byte, 1 duplicate batch_id
    assert failures == 2
    assert "ARCHIVED" in out
    assert (tmp_path / "archive").exists()


def test_pipeline_skips_an_already_archived_data_set(capsys):
    cli.generate_sample_files()
    cli.run_pipeline()
    capsys.readouterr()

    cli.run_pipeline()

    assert "SKIPPED" in capsys.readouterr().out
