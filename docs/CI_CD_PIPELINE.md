# CI/CD Pipeline

This document describes the continuous integration / continuous delivery pipeline
for the MEDDATA trial-data tool, the stages and jobs it contains, why each stage
exists, and how to run, extend and troubleshoot it.

It maps directly to **LO3 3.2** (containerisation) and **LO3 3M1** (create and
deploy a CI/CD pipeline with suitable stages and jobs).

---

## 1. Where the pipeline lives

| File | Purpose |
| --- | --- |
| `.github/workflows/ci-cd.yml` | The pipeline that actually runs on every push and pull request (GitHub Actions). |
| `Jenkinsfile` | The same stage sequence expressed as a declarative Jenkins pipeline, for a self-hosted controller. |
| `Dockerfile` | Builds the deployable container image (the artefact the pipeline packages). |
| `docker-compose.yml` | The deployment unit: the app service, plus an optional FTP server for local testing. |
| `pyproject.toml` | Single source of truth for lint (ruff) and test (pytest) configuration, so local runs and CI runs behave identically. |
| `requirements-dev.txt` | Everything the pipeline needs (`requests`, `pytest`, `pytest-cov`, `pyftpdlib`, `ruff`). |

## 2. Triggers

The pipeline runs on:

* every push to any branch (`push: branches: ["**"]`),
* every pull request targeting `main`,
* version tags (`v*`),
* manual dispatch from the Actions tab (`workflow_dispatch`).

`concurrency` is set per-ref, so pushing twice in quick succession cancels the
stale run instead of queueing it.

## 3. Stages and jobs

The five stages run as a fan-in chain — each `needs:` the previous one, so a
failure short-circuits everything downstream and nothing broken can ever reach
the registry.

```
push / PR
   │
   ├─ Stage 1  Lint ................ ruff check (style, imports, bugbear)
   │
   ├─ Stage 2  Unit tests .......... pytest -m "not integration"
   │                                 matrix: Python 3.11 + 3.12
   │                                 artefacts: test-results.xml, coverage.xml
   │
   ├─ Stage 3  Integration tests ... pytest -m integration
   │                                 real FTP server (pyftpdlib) on a random port
   │
   ├─ Stage 4  Build + smoke test .. docker buildx build  →  docker run ... self-test
   │                                 push to ghcr.io on non-PR builds
   │
   └─ Stage 5  Deploy (staging) .... main only; pulls the published image and
                                     brings the stack up with docker compose
```

### Stage 1 — Lint

Checks out the code and runs `ruff check --output-format=github .`, so any style
or unused-import problem is annotated inline on the pull request diff. Rules and
line length come from `[tool.ruff]` in `pyproject.toml`.

### Stage 2 — Unit tests

Runs the fast, isolated tests (the base of the test pyramid) on a **matrix** of
Python 3.11 and 3.12, proving the tool is not tied to one interpreter. Each
matrix leg uploads its JUnit XML and coverage XML as build artefacts, so the
results of an individual run can be inspected long after the run finished.

`fail-fast: false` means one interpreter failing does not hide the result of the
other.

### Stage 3 — Integration tests

Runs only the tests marked `@pytest.mark.integration`: `tests/test_ftp_client.py`
starts a real FTP server in-process with `pyftpdlib` on a random free port and
exercises list / download / upload against it. These are slower (~15 s) and are
therefore a separate stage, which keeps fast feedback fast.

### Stage 4 — Build + smoke test the image (packaging)

1. `docker/setup-buildx-action` prepares BuildKit with a GitHub Actions layer cache.
2. `docker/metadata-action` derives image tags: branch name, PR ref, semver from
   tags, short SHA, and `latest` on the default branch.
3. The image is built and **loaded locally first**, then smoke-tested with
   `docker run --rm meddata:ci cli.py self-test`. The smoke test generates a known
   good/bad sample set inside the container, runs the validation pipeline, and
   exits non-zero if the invalid files were not rejected. A container that cannot
   do its job never gets published.
4. Only if the smoke test passes, and only for non-PR builds, is the image pushed
   to `ghcr.io/<owner>/<repo>`, using the automatically provided `GITHUB_TOKEN`
   (`permissions: packages: write`). Pull requests build and test but never push,
   which is the standard safeguard against untrusted code publishing artefacts.

### Stage 5 — Deploy (staging)

Guarded by `if: github.ref == 'refs/heads/main'` and bound to the `staging`
GitHub Environment, so protection rules or manual approval can be attached later
without touching the YAML. It logs in to GHCR, pulls the freshly published
`:latest` image, and brings the stack up with
`docker compose up --exit-code-from app --abort-on-container-exit` — the deploy
therefore verifies itself: if the deployed container exits non-zero the job
fails. A short markdown summary of what was deployed is written to
`$GITHUB_STEP_SUMMARY`.

## 4. The container image

`Dockerfile` uses `python:3.12-slim`, installs runtime dependencies from
`requirement.txt` **before** copying the source (so dependency layers stay
cached), creates the archive/download directories, and drops to a non-root
`appuser`. `ENTRYPOINT ["python"]` with `CMD ["cli.py", "self-test"]` means any
command can be selected at run time:

```bash
docker build -t meddata:local .
docker run --rm meddata:local cli.py self-test     # pipeline smoke test
docker run --rm -it meddata:local cli.py menu      # interactive UI
docker run --rm -e FTP_HOST=... -e FTP_USER=... -e FTP_PASSWORD=... \
    meddata:local cli.py fetch                     # download + validate from FTP
```

## 5. Non-interactive CLI commands the pipeline relies on

The original CLI was an interactive menu, which a pipeline cannot drive. The
following sub-commands were added so every stage is scriptable:

| Command | Description |
| --- | --- |
| `cli.py generate` | Generate the good/bad sample CSV files. |
| `cli.py validate` | Validate everything in `sample_data/`. |
| `cli.py pipeline` | Validate, archive valid files, log invalid ones. |
| `cli.py fetch` | Download from the FTP server described by `FTP_HOST`, `FTP_USER`, `FTP_PASSWORD`, `FTP_PORT`, `FTP_DIR`, then run the pipeline. |
| `cli.py self-test` | The CI smoke test: generate, run the pipeline, assert bad files were rejected, exit 0/1. |
| `cli.py menu` (default) | The original interactive menu. |

## 6. Running the same checks locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

ruff check .                      # Stage 1
pytest -m "not integration"       # Stage 2
pytest -m integration             # Stage 3
docker build -t meddata:local .   # Stage 4
docker run --rm meddata:local cli.py self-test
docker compose up --exit-code-from app --abort-on-container-exit   # Stage 5
```

Because both the pipeline and the developer read their configuration from
`pyproject.toml`, "it passes locally" and "it passes in CI" mean the same thing.

## 7. Viewing pipeline evidence

* **Runs:** repository → **Actions** tab → *CI/CD Pipeline*. Each run shows the
  five stages, their duration, and their logs.
* **Test/coverage artefacts:** at the bottom of a run summary
  (`unit-test-reports-py3.11`, `unit-test-reports-py3.12`).
* **Published images:** repository → **Packages** → `my-project`.
* **Deployments:** repository → **Environments** → `staging`.

## 8. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| Stage 4 fails at *Push image to GHCR* with `denied` | The repository's Actions permissions need *Read and write*: **Settings → Actions → General → Workflow permissions**. |
| Stage 5 never runs | It is intentionally limited to `main`; branch and PR runs stop after Stage 4. |
| `PermissionError: archive/...` inside the container | The named volume must inherit ownership from the image; `Dockerfile` creates `/app/archive` before `chown -R appuser /app`. |
| Integration tests hang | A firewall or sandbox is blocking loopback FTP data connections; the server binds `127.0.0.1` on a random port. |

## 9. Why these stages

The order mirrors the cost and confidence of each check: lint (seconds) fails the
cheapest mistakes first, unit tests prove the discrete validation rules, the
integration stage proves the FTP layer against a real server, packaging proves
the artefact runs, and deployment proves the published artefact runs where it is
delivered. Every stage is a gate for the next, so `main` always holds a
container image that has been linted, tested, built and executed.
