#!/usr/bin/env python3
"""
validator.py
------------
Core validation logic for MED_DATA_*.csv files (Task 1 – validation checks).

Public functions
~~~~~~~~~~~~~~~~
* ``check_name(name: str) -> Optional[str]``
    → ``None`` if the filename matches ``MED_DATA_YYYYMMDDHHMMSS.csv``,
      otherwise a short error message.

* ``process_file(file_path: Path) -> List[str]``
    → Empty list → file is **valid**.  
      Non-empty list → one message per problem found.

The function performs **all** the discrete checks required by the brief:

1. Zero-byte file  
2. Missing / wrong header row  
3. Wrong column count on any row  
4. Duplicate ``batch_id`` inside the same file  
5. ``readingX`` values that are not floats, ≥10.0, or have >3 decimal places  

All checks are **order-independent** and produce **human-readable** messages
that can be written straight into an error-log (JSON, CSV, etc.).
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import List, Optional

# --------------------------------------------------------------------------- #
# Constants (shared with the generator – keep them identical)
# --------------------------------------------------------------------------- #
HEADER: List[str] = ["batch_id", "timestamp"] + [f"reading{i}" for i in range(1, 11)]

# MED_DATA_YYYYMMDDHHMMSS.csv  → 14 digits + ".csv"
NAME_PATTERN: re.Pattern = re.compile(r"^MED_DATA_(\d{14})\.csv$", re.IGNORECASE)

# Allowed reading format: 123, 123.4, 123.45, 123.456  (0-3 decimals)
VALUE_PATTERN: re.Pattern = re.compile(r"^\d+(\.\d{1,3})?$")


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def check_name(name: str) -> Optional[str]:
    """
    Validate a **filename** (without path).

    Returns
    -------
    ``None`` if the name is correct, otherwise a short error string.
    """
    if NAME_PATTERN.match(name):
        return None
    return f"Invalid filename format: {name}"


def process_file(file_path: Path) -> List[str]:
    """
    Run the full suite of validation checks on *file_path*.

    Parameters
    ----------
    file_path: pathlib.Path
        Path to the CSV file to validate.

    Returns
    -------
    List[str]
        Empty list → **valid**.  
        Each element is a separate, human-readable issue.
    """
    issues: List[str] = []

    # ------------------------------------------------------------------- #
    # 1. Existence & zero-byte check
    # ------------------------------------------------------------------- #
    if not file_path.is_file():
        return [f"File not found: {file_path}"]

    if file_path.stat().st_size == 0:
        return ["Zero-byte file"]

    # ------------------------------------------------------------------- #
    # 2. Open as CSV and iterate line-by-line
    # ------------------------------------------------------------------- #
    try:
        with file_path.open(newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header_row = next(reader, None)

            # ---- header checks ------------------------------------------ #
            if header_row is None:
                return ["Missing header row"]
            if header_row != HEADER:
                return [f"Invalid header: {header_row!r} (expected {HEADER!r})"]

            # ---- data rows ---------------------------------------------- #
            seen_batch_ids: set[str] = set()

            for line_no, row in enumerate(reader, start=2):   # start at line 2
                # column count
                if len(row) != len(HEADER):
                    issues.append(
                        f"Line {line_no}: wrong column count ({len(row)} != {len(HEADER)})"
                    )
                    continue  # skip further checks on this malformed row

                batch_id = row[0].strip()
                timestamp = row[1].strip()

                # duplicate batch_id
                if batch_id in seen_batch_ids:
                    issues.append(f"Line {line_no}: duplicate batch_id '{batch_id}'")
                else:
                    seen_batch_ids.add(batch_id)

                # reading columns (index 2-11)
                for idx in range(2, 12):
                    raw = row[idx].strip()
                    field_name = HEADER[idx]

                    # ---- a) must be a float ---------------------------------
                    try:
                        value = float(raw)
                    except ValueError:
                        issues.append(
                            f"Line {line_no} {field_name}: not a number – '{raw}'"
                        )
                        continue

                    # ---- b) must be < 10.0 ----------------------------------
                    if value >= 10.0:
                        issues.append(
                            f"Line {line_no} {field_name}: value >= 10.0 – {value}"
                        )

                    # ---- c) formatting: 0-3 decimal places ------------------
                    if not VALUE_PATTERN.match(raw):
                        issues.append(
                            f"Line {line_no} {field_name}: bad format – '{raw}'"
                        )

    except csv.Error as exc:
        issues.append(f"CSV parsing error: {exc}")
    except UnicodeDecodeError as exc:
        issues.append(f"Encoding error (not UTF-8): {exc}")
    except Exception as exc:  # pragma: no cover – unexpected
        issues.append(f"Unexpected error: {type(exc).__name__}: {exc}")

    return issues


# --------------------------------------------------------------------------- #
# Demo / quick sanity-check when the file is executed directly
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    from pathlib import Path

    SAMPLE_DIR = Path(__file__).parent / "sample_data"
    for csv_file in SAMPLE_DIR.glob("*.csv"):
        print(f"\n--- {csv_file.name} ---")
        name_err = check_name(csv_file.name)
        if name_err:
            print(f"NAME → {name_err}")
        else:
            print("NAME → OK")
        for msg in process_file(csv_file):
            print(f"   • {msg}")
        if not process_file(csv_file):
            print("   → VALID")