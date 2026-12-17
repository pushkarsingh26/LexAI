# LexAI

LexAI is the Cited Legal Research Assistant for Indian IT and Data Protection Law, a five-day practical assessment for the Cehpoint AI Engineering Intern position. The Phase 1 landing screen shows live API and SQLite readiness.

## Local setup on Windows

Verified with Python 3.14.3, Node.js 24.11.0, and npm 11.6.1. Run these commands from the repository root in PowerShell.

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip --timeout 15 --retries 1 install -r backend/requirements.txt
npm --prefix frontend ci --fetch-timeout=15000 --fetch-retries=1
```

Defaults work for the addresses below. To override them, run `Copy-Item .env.example .env` and edit the root `.env`. The backend reads `LEXAI_DATABASE_PATH`, `LEXAI_CORS_ORIGINS` (a JSON array of exact origins), and `LEXAI_LOG_LEVEL`. Vite reads the public `VITE_API_BASE_URL` at startup and build time. Keep secrets out of all `VITE_` settings.

## Start LexAI

Open two PowerShell terminals at the repository root. Start the backend in the first.

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Start the frontend in the second.

```powershell
npm --prefix frontend run dev
```

Open [LexAI](http://127.0.0.1:5173). The status panel checks [GET /health](http://127.0.0.1:8000/health) and reports **Backend connected** when the API can query SQLite. Use **Check again** after restarting the backend. Press Ctrl+C in each terminal to stop the services.

## Run checks

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q
Pop-Location
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

For phase scope, planned work, and recorded checks, see [project context](docs/PROJECT_CONTEXT.md), [progress](docs/PROGRESS.md), and [test results](docs/TEST_RESULTS.md).

## Reproduce the official corpus

After installing the backend dependencies, use the same virtual environment from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe -m pip --timeout 15 --retries 1 install -r scripts/requirements-corpus.txt
.\backend\.venv\Scripts\python.exe scripts/download_corpus.py
.\backend\.venv\Scripts\python.exe scripts/download_corpus.py --check
```

The downloader verifies local copies before fetching and checks new downloads against pinned hashes in [data/sources.json](data/sources.json). Review [corpus sources](docs/CORPUS.md) before changing a pinned edition or redistributing files.

## Parse the core documents

After reproducing the official corpus, run these commands from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe -m pip --timeout 15 --retries 1 install -r scripts/requirements-parser.txt
.\backend\.venv\Scripts\python.exe scripts/parse_corpus.py
```

Outputs are written under `data/processed/`. Read `parsing_report.json` for diagnostics, `provisions.jsonl` for records and citations, and `source_notes.json` for page-indexed editorial footnotes. Resolve any report errors before importing records into the database. To use a different registry or output directory, see `scripts/parse_corpus.py --help`.
