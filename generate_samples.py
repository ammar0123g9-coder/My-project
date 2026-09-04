#!/usr/bin/env python3
"""
generate_sample.py
------------------
Automation script for Task 2 (LO2 2.1).

Generates:
* 1 valid CSV (MED_DATA_20230603140104.csv)
* 1 zero-byte file (MED_DATA_20230603140105.csv)
* 1 file with duplicated batch_id (MED_DATA_20230603140106.csv)

All files land in ./sample_data/ (created automatically).

You can import the helper functions from other modules / tests.
"""

from __future__ import annotations

import csv
from pathlib import Path
from random import uniform, randint
from typing import List

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #
HEAD: List[str] = ["batch_id", "timestamp"] + [f"reading{i}" for i in range(1, 11)]

SAMPLE_DIR = Path(__file__).parent / "sample_data"


# --------------------------------------------------------------------------- #
# Core helpers
# --------------------------------------------------------------------------- #
def _write_rows(path: Path, rows: List[List[str]]) -> None:
    """Write a list of rows with csv.writer (RFC-4180 compliant)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def _random_reading() -> str:
    """Return a stringified float 0.000-9.999 with 3 decimals."""
    return f"{uniform(0, 9.999):.3f}"


# --------------------------------------------------------------------------- #
# Public generators (the ones you already used)
# --------------------------------------------------------------------------- #
def create_valid_file(file_path: Path, count: int = 10) -> None:
    """
    Create a **perfect** CSV file.

    * ``count`` rows of data
    * unique ``batch_id`` per row
    * timestamp fixed to ``14:01:04`` (as in the brief example)
    """
    rows: List[List[str]] = [HEAD]

    for _ in range(count):
        batch_id = str(randint(1, 999_999))
        timestamp = "14:01:04"
        readings = [_random_reading() for _ in range(10)]
        rows.append([batch_id, timestamp] + readings)

    _write_rows(file_path, rows)


def make_zero_byte(file_path: Path) -> None:
    """Create an empty (0-byte) file – an invalid case."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.touch()


def create_duplicate_ids(file_path: Path) -> None:
    """
    Create a CSV that contains **two identical batch_id** rows.
    (the brief says duplication inside a single file → reject)
    """
    rows: List[List[str]] = [HEAD]

    # same batch_id appears twice – different timestamps to show the problem
    batch_id = "55"
    rows.append([batch_id, "14:01:04"] + [_random_reading() for _ in range(10)])
    rows.append([batch_id, "14:01:05"] + [_random_reading() for _ in range(10)])

    _write_rows(file_path, rows)


def create_invalid_name(directory: Path) -> Path:
    """
    Helper used by the demo below – creates a file with a **wrong** name
    inside *directory* and returns the full Path.
    """
    bad_path = directory / "BADNAME_20230101.csv"
    create_valid_file(bad_path, count=5)
    return bad_path


# --------------------------------------------------------------------------- #
# Demo / CLI entry-point (exactly what you had before)
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    SAMPLE_DIR.mkdir(exist_ok=True)

    # 1. Valid file
    create_valid_file(SAMPLE_DIR / "MED_DATA_20230603140104.csv")

    # 2. Zero-byte file
    make_zero_byte(SAMPLE_DIR / "MED_DATA_20230603140105.csv")

    # 3. Duplicate batch_id file
    create_duplicate_ids(SAMPLE_DIR / "MED_DATA_20230603140106.csv")

    # (optional) show the extra invalid-name case
    create_invalid_name(SAMPLE_DIR)

    print(f"Sample files created in: {SAMPLE_DIR.resolve()}")