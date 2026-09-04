# cli.py
from pathlib import Path
from validator import process_file
from ftp_client import FTPClient
from generate_samples import (
    create_valid_file,
    make_zero_byte,
    create_duplicate_ids
)
import os

SAMPLE_DIR = Path("sample_data")
TMP_DIR = Path("tmp_downloads")


def generate_sample_files():
    SAMPLE_DIR.mkdir(exist_ok=True)

    create_valid_file(SAMPLE_DIR / "MED_DATA_20230603140104.csv")
    make_zero_byte(SAMPLE_DIR / "MED_DATA_20230603140105.csv")
    create_duplicate_ids(SAMPLE_DIR / "MED_DATA_20230603140106.csv")

    print("✅ Sample CSV files created.")


def validate_local_folder():
    if not SAMPLE_DIR.exists():
        print("❌ sample_data/ folder does not exist.")
        return

    print("🔍 Validating CSV files...\n")

    for file in SAMPLE_DIR.glob("*.csv"):
        errors = process_file(file)
        if errors:
            print(f"❌ {file.name} has errors:")
            for e in errors:
                print("   -", e)
        else:
            print(f"✅ {file.name} is valid")

    print("\n✔ Validation complete.")


def download_from_ftp():
    print("\n=== FTP DOWNLOAD ===")

    host = input("FTP Host: ")
    user = input("FTP Username: ")
    passwd = input("FTP Password: ")

    ftp = FTPClient(host=host, user=user, passwd=passwd, remote_dir="/")

    print("🔌 Connecting to FTP...")
    try:
        ftp.connect()
        print("✅ Connected.")
    except Exception as e:
        print("❌ FTP connection failed:", e)
        return

    print("📄 Fetching MED_DATA files...")
    files = ftp.list_med_files()

    if not files:
        print("⚠ No MED_DATA_*.csv files found on FTP.")
        ftp.close()
        return

    print(f"📥 Found {len(files)} files. Downloading...\n")

    TMP_DIR.mkdir(exist_ok=True)

    for fn in files:
        local_path = ftp.download_file(fn, TMP_DIR)
        print(f"✔ Downloaded: {local_path}")

    ftp.close()
    print("\n🎉 FTP download completed.")


def main():
    while True:
        print("\n==== MEDDATA PIPELINE ====")
        print("1. Generate Sample Files")
        print("2. Validate sample_data/ Folder")
        print("3. Download MED_DATA_* from FTP")
        print("4. Exit")

        choice = input("\nChoose option: ")

        if choice == "1":
            generate_sample_files()
        elif choice == "2":
            validate_local_folder()
        elif choice == "3":
            download_from_ftp()
        elif choice == "4":
            print("👋 Exiting...")
            break
        else:
            print("❌ Invalid choice. Try again.")


if __name__ == "__main__":
    main()
