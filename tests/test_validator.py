"""TDD test suite for the discrete CSV validation rules (validator.py)."""

import csv
from pathlib import Path

import pytest

from generate_samples import (
    HEAD,
    create_duplicate_ids,
    create_valid_file,
    make_zero_byte,
)
from validator import check_name, process_file


def write_csv(path: Path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)
    return path


def good_row(batch_id="55"):
    return [batch_id, "14:01:04"] + [f"{i / 10:.3f}" for i in range(1, 11)]


# --------------------------------------------------------------------------- #
# Filename convention: MED_DATA_YYYYMMDDHHMMSS.csv
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "name",
    ["MED_DATA_20230603140104.csv", "MED_DATA_20251031091834.csv"],
)
def test_check_name_accepts_valid_names(name):
    assert check_name(name) is None


@pytest.mark.parametrize(
    "name",
    [
        "BADNAME_20230101.csv",
        "MED_DATA_202306031401.csv",
        "MED_DATA_20230603140104.txt",
        "med_data.csv",
    ],
)
def test_check_name_rejects_invalid_names(name):
    assert check_name(name) is not None


# --------------------------------------------------------------------------- #
# File-level checks
# --------------------------------------------------------------------------- #
def test_missing_file(tmp_path):
    issues = process_file(tmp_path / "MED_DATA_20230603140104.csv")
    assert any("File not found" in i for i in issues)


def test_zero_byte_file(tmp_path):
    path = tmp_path / "MED_DATA_20230603140105.csv"
    make_zero_byte(path)
    assert process_file(path) == ["Zero-byte file"]


def test_valid_file_has_no_issues(tmp_path):
    path = tmp_path / "MED_DATA_20230603140104.csv"
    create_valid_file(path)
    assert process_file(path) == []


# --------------------------------------------------------------------------- #
# Header checks
# --------------------------------------------------------------------------- #
def test_missing_header_row(tmp_path):
    path = tmp_path / "MED_DATA_20230603140104.csv"
    path.write_text("", encoding="utf-8")
    path.write_bytes(b"\n")
    assert process_file(path) != []


def test_misspelt_header_is_rejected(tmp_path):
    header = ["batch"] + HEAD[1:]
    path = write_csv(tmp_path / "MED_DATA_20230603140104.csv", [header, good_row()])
    assert any("Invalid header" in i for i in process_file(path))


# --------------------------------------------------------------------------- #
# Row-level checks
# --------------------------------------------------------------------------- #
def test_missing_column_on_a_row(tmp_path):
    path = write_csv(
        tmp_path / "MED_DATA_20230603140104.csv", [HEAD, good_row()[:-1]]
    )
    assert any("wrong column count" in i for i in process_file(path))


def test_duplicate_batch_id_in_one_file(tmp_path):
    path = tmp_path / "MED_DATA_20230603140106.csv"
    create_duplicate_ids(path)
    assert any("duplicate batch_id" in i for i in process_file(path))


def test_reading_of_ten_or_greater_is_invalid(tmp_path):
    row = good_row()
    row[2] = "10.000"
    path = write_csv(tmp_path / "MED_DATA_20230603140104.csv", [HEAD, row])
    assert any(">= 10.0" in i for i in process_file(path))


def test_reading_with_more_than_three_decimals_is_invalid(tmp_path):
    row = good_row()
    row[5] = "1.23456"
    path = write_csv(tmp_path / "MED_DATA_20230603140104.csv", [HEAD, row])
    assert any("bad format" in i for i in process_file(path))


def test_non_numeric_reading_is_invalid(tmp_path):
    row = good_row()
    row[3] = "abc"
    path = write_csv(tmp_path / "MED_DATA_20230603140104.csv", [HEAD, row])
    assert any("not a number" in i for i in process_file(path))


def test_all_ten_readings_are_checked(tmp_path):
    row = good_row()
    for idx in range(2, 12):
        row[idx] = "99.0"
    path = write_csv(tmp_path / "MED_DATA_20230603140104.csv", [HEAD, row])
    assert len([i for i in process_file(path) if ">= 10.0" in i]) == 10
