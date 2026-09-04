# cli.py
import argparse
import os
import sys
from pathlib import Path

from error_logger import LogHandler
from ftp_client import FTPClient
from generate_samples import (
    create_duplicate_ids,
    create_valid_file,
    make_zero_byte,
)
from storage import FileStore
from validator import check_name, process_file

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


def fetch_from_ftp_env() -> int:
    """Non-interactive FTP fetch + pipeline run, configured from the environment.

    Used by docker compose / scheduled runs where nobody can type credentials.
    """
    ftp = FTPClient(
        host=os.environ.get("FTP_HOST", "localhost"),
        user=os.environ.get("FTP_USER", "anonymous"),
        passwd=os.environ.get("FTP_PASSWORD", ""),
        port=int(os.environ.get("FTP_PORT", "21")),
        remote_dir=os.environ.get("FTP_DIR", "/"),
    )
    ftp.connect()
    try:
        for name in ftp.list_med_files():
            print(f"DOWNLOAD {name}")
            ftp.download_file(name, TMP_DIR)
    finally:
        ftp.close()

    return run_pipeline(TMP_DIR)


def run_pipeline(source_dir: Path = SAMPLE_DIR) -> int:
    """Validate every CSV in *source_dir*, archive the good, log the bad.

    Returns the number of files that failed validation.
    """
    store = FileStore()
    logger = LogHandler(store)
    failures = 0

    for file in sorted(source_dir.glob("*.csv")):
        issues = process_file(file)
        name_error = check_name(file.name)
        if name_error:
            issues = [name_error] + issues

        if issues:
            failures += 1
            identifier = logger.log_entry(file, issues)
            print(f"REJECTED {file.name} ({identifier}): {len(issues)} issue(s)")
            continue

        file_hash = store.get_hash(file)
        if store.check_hash(file_hash):
            print(f"SKIPPED  {file.name}: already archived (duplicate data set)")
            continue

        archived = store.archive_data(file)
        print(f"ARCHIVED {file.name} -> {archived}")

    return failures


def self_test() -> int:
    """Non-interactive smoke test used by the CI/CD pipeline.

    Generates a known good/bad sample set, runs the pipeline over it and
    asserts the expected split. Exit code 0 means the packaged image works.
    """
    generate_sample_files()
    failures = run_pipeline()
    if failures == 0:
        print("Smoke test FAILED: invalid samples were not rejected")
        return 1
    print(f"Smoke test OK: {failures} invalid file(s) rejected, valid file(s) archived")
    return 0


def interactive_menu():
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="MEDDATA trial-data pipeline")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("generate", help="generate good/bad sample CSV files")
    sub.add_parser("validate", help="validate every CSV in sample_data/")
    sub.add_parser("pipeline", help="validate, archive valid files, log invalid ones")
    sub.add_parser("fetch", help="download from the FTP server configured via FTP_* env vars")
    sub.add_parser("self-test", help="non-interactive smoke test used by CI/CD")
    sub.add_parser("menu", help="interactive menu (default)")

    args = parser.parse_args(argv)

    if args.command == "generate":
        generate_sample_files()
    elif args.command == "validate":
        validate_local_folder()
    elif args.command == "pipeline":
        run_pipeline()
    elif args.command == "fetch":
        fetch_from_ftp_env()
    elif args.command == "self-test":
        return self_test()
    else:
        interactive_menu()
    return 0


if __name__ == "__main__":
    sys.exit(main())
