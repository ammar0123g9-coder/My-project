# MEDDATA — pharmaceutical trial data downloader & validator

Command-line tool for Centrala University's School of Medicine: it searches a
partner FTP server for trial-data CSV exports, downloads unseen files, filters
them through a sequence of discrete validation checks, archives valid files in a
date/time hierarchy, and logs invalid ones.

[![CI/CD Pipeline](https://github.com/ammar0123g9-coder/My-project/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/ammar0123g9-coder/My-project/actions/workflows/ci-cd.yml)

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

python cli.py generate      # create good/bad sample CSVs
python cli.py pipeline      # validate, archive valid, log invalid
python cli.py menu          # interactive menu
pytest                      # run the test suite
```

Or containerised:

```bash
docker build -t meddata:local .
docker run --rm meddata:local cli.py self-test
docker compose up --exit-code-from app --abort-on-container-exit
```

## Layout

| Path | Purpose |
| --- | --- |
| `cli.py` | User interface: interactive menu plus scriptable sub-commands. |
| `validator.py` | The discrete validation rules (filename, header, columns, duplicate `batch_id`, reading ranges/format, zero-byte). |
| `ftp_client.py` | FTP search / download / upload. |
| `storage.py` | SQLite-backed de-duplication (MD5 hash per data set) and `archive/YYYY/MM/DD/HHMMSS/` storage. |
| `error_logger.py` | Singleton error-log handler; optionally attaches a GUID from the uuidtools API. |
| `generate_samples.py` | Automation script that generates valid and deliberately broken sample files. |
| `tests/` | Unit tests for the validation rules and store, plus FTP integration tests against a real in-process server. |
| `docs/CI_CD_PIPELINE.md` | **Full CI/CD pipeline documentation.** |

## Validation rules

A file is accepted only when all of the following hold:

1. Filename matches `MED_DATA_YYYYMMDDHHMMSS.csv`.
2. The file is not zero bytes.
3. The header row is exactly `batch_id,timestamp,reading1..reading10`.
4. Every row has 12 columns.
5. No `batch_id` appears twice in the same file.
6. All 10 readings are numeric, `< 10.0`, with at most three decimal places.

Rejected files are recorded in the SQLite error log and in a sibling `.log` file;
accepted files are hashed so the same data set is never archived twice.

## CI/CD

Every push and pull request runs a five-stage pipeline — lint, unit tests
(Python 3.11 + 3.12), FTP integration tests, container build with a smoke test
and publish to GHCR, then a staging deployment on `main`. See
[docs/CI_CD_PIPELINE.md](docs/CI_CD_PIPELINE.md) for the full description,
including how to run each stage locally and how to read the evidence in the
Actions tab. A `Jenkinsfile` mirrors the same stages for a self-hosted Jenkins
controller.
