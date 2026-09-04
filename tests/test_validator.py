# meddata/validator.py
import csv
import re
from typing import List, Tuple, Optional

# Expected header exactly as specified in the brief
EXPECTED_HEADER = ["batch_id", "timestamp"] + [f"reading{i}" for i in range(1, 11)]
FILENAME_RE = re.compile(r"^MED_DATA_(\d{14})\.csv$")

# Regex to validate numeric representation: digits with up to 3 decimal places
NUM_RE = re.compile(r"^\d+(\.\d{1,3})?$")  # e.g., 9.875 or 0.005 or 3

def check_filename_format(filename: str) -> Optional[str]:
    """Return error message if filename invalid, otherwise None."""
    if not FILENAME_RE.match(filename):
        return f"Invalid filename format: {filename}"
    return None

def validate_csv_file(path: str) -> List[str]:
    """
    Run a sequence of discrete validation checks.
    Returns a list of error messages (empty list if file is valid).
    """
    errors: List[str] = []
    # zero-byte check
    try:
        with open(path, "rb") as fbin:
            first = fbin.read(1)
            if first == b"":
                errors.append("Zero-byte file")
                return errors
    except FileNotFoundError:
        return ["File not found"]

    # open using csv reader and validate
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if header is None:
                errors.append("Missing header row")
                return errors
            # enforce exact header names (misspelt headers are considered invalid per brief)
            if header != EXPECTED_HEADER:
                errors.append(f"Invalid header: {header}")
                # We continue to attempt to parse but typically reject file
                return errors

            seen_batch_ids = set()
            for lineno, row in enumerate(reader, start=2):
                if len(row) != len(EXPECTED_HEADER):
                    errors.append(f"Line {lineno}: wrong column count ({len(row)})")
                    # continue checking other rows to capture all issues
                    continue

                batch_id = row[0]
                if batch_id in seen_batch_ids:
                    errors.append(f"Duplicate batch_id {batch_id} found (line {lineno})")
                else:
                    seen_batch_ids.add(batch_id)

                # Validate each reading (fields index 2..11)
                for i in range(2, 12):
                    raw = row[i].strip()
                    # must be a float
                    try:
                        val = float(raw)
                    except Exception:
                        errors.append(f"Line {lineno} field {EXPECTED_HEADER[i]} not float: '{raw}'")
                        continue
                    # value must be < 10.0
                    if val >= 10.0:
                        errors.append(f"Line {lineno} field {EXPECTED_HEADER[i]} >= 10.0: {val}")
                    # format must be up to 3 decimal places (string check)
                    if not NUM_RE.match(raw):
                        errors.append(f"Line {lineno} field {EXPECTED_HEADER[i]} not up to 3 decimal places: '{raw}'")
    except csv.Error as e:
        errors.append(f"CSV parse error: {e}")
    except Exception as e:
        errors.append(f"Unhandled error while validating: {e}")

    return errors
