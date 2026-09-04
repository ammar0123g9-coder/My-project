import csv
from pathlib import Path
from random import randint, uniform

HEADERS = ["batch_id", "timestamp"] + [f"reading{i}" for i in range(1, 11)]

def create_valid_data(file_path: Path, count=10):
    with file_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(HEADERS)
        for _ in range(count):
            id_val = str(randint(1, 999999))
            time_val = "14:01:04"
            data_vals = [f"{uniform(0, 9.999):.3f}" for _ in range(10)]
            writer.writerow([id_val, time_val] + data_vals)

def create_empty_file(file_path: Path):
    file_path.touch()

def create_repeated_ids(file_path: Path):
    with file_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(HEADERS)
        writer.writerow(["55", "14:01:04"] + [f"{uniform(0, 9.9):.3f}" for _ in range(10)])
        writer.writerow(["55", "14:01:05"] + [f"{uniform(0, 9.9):.3f}" for _ in range(10)])

if __name__ == "__main__":
    out_dir = Path("sample_data")
    out_dir.mkdir(exist_ok=True)

    create_valid_data(out_dir / "MED_DATA_20230603140104.csv")
    create_empty_file(out_dir / "MED_DATA_20230603140105.csv")
    create_repeated_ids(out_dir / "MED_DATA_20230603140106.csv")

    print("✅ Sample data files created in:", out_dir.resolve())