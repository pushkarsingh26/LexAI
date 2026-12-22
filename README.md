# LexAI

LexAI is the Cited Legal Research Assistant for Indian IT and Data Protection Law, a five-day practical assessment for the Cehpoint AI Engineering Intern position. The Day 2 research application combines hybrid retrieval, verified citations and evidence-based refusal.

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

## Import the SQLite knowledge base

After parsing the corpus, run this command from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe scripts/ingest_corpus.py
```

The database defaults to `data/lexai.sqlite3` and uses the same `LEXAI_DATABASE_PATH` as the API. A repeated import of the same corpus inserts zero rows. An input that conflicts with an existing snapshot rolls back.

With the backend running, use [GET /documents](http://127.0.0.1:8000/documents) for source metadata and [GET /sections/it-act-2000:section:66C](http://127.0.0.1:8000/sections/it-act-2000:section:66C) for an exact provision, its original text, and citation metadata.

## Ask a cited research question

Use the research form in the web app after importing the corpus. It calls `POST /research` with a JSON `question`. Each validated citation includes its exact stored excerpt, physical PDF pages, source digest, and official URL. Select a citation to open its full provision.

Set credentials in the root `.env` using [.env.example](.env.example) as the reference. Gemini is primary. An empty Gemini model selects `gemini-4-hydrogen`, and an empty base URL selects Google's official endpoint. Process environment variables normally take precedence. Set `LEXAI_GEMINI_KEY_SOURCE=dotenv` to use the root file's Gemini key when a stale process credential is present. Restart the backend after changing credentials.

The verified NVIDIA fallback uses `LEXAI_LLM_FALLBACK_PROVIDERS=nvidia` and `LEXAI_NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b`. Set `LEXAI_LLM_FREE_QUOTA_PROVIDERS=nvidia` when using the free hosted quota. OpenRouter accepts `:free` models and `openrouter/free`. Groq also requires an explicit model and confirmed free quota. Use an unbilled or free-quota project when testing. [Gemini pricing](https://aistudio.google.com/docs/pricing#gemini-4-hydrogen) · [NVIDIA free endpoint](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b)

The backend sends the question and selected statutory excerpts to a configured provider. Keep confidential client details out of the form. The research result distinguishes insufficient corpus evidence from provider outages and unverifiable responses.

The [Day 1 milestone report](docs/DAY_1_REPORT.md) records the v0.1.0 acceptance checks and Day 2 plan.

## Keyword retrieval

SQLite FTS5 is the active keyword retriever. The API initializes the indexes at startup, and corpus ingestion refreshes them in the same transaction. To rebuild the indexes or reproduce the small retrieval benchmark, run from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe scripts/index_fts.py
.\backend\.venv\Scripts\python.exe scripts/benchmark_retrieval.py --method lexical --runs 5
.\backend\.venv\Scripts\python.exe scripts/benchmark_retrieval.py --method fts5 --runs 5
```

The benchmark uses [11 smoke cases](evaluation/retrieval_smoke.json) and requires no LLM requests. The retained lexical implementation is the Day 1 comparison baseline.

## Local semantic retrieval

Install the optional CPU semantic dependencies in the existing environment, cache the pinned model, and build its local index.

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r scripts/requirements-semantic.txt
.\backend\.venv\Scripts\python.exe scripts/semantic_index.py download
.\backend\.venv\Scripts\python.exe scripts/semantic_index.py build
.\backend\.venv\Scripts\python.exe scripts/semantic_index.py benchmark --top-k 10
```

The model and normalized NumPy index are stored under `data/processed/`. The original all-MiniLM-L6-v2 ONNX export runs offline on CPU, with 256-token truncation, attention-mask mean pooling and L2 normalization. The build reuses unchanged chunk vectors by their IDs and text digests. The semantic retriever rejects missing or stale indexes. The research API combines FTS5/BM25 and local semantic ranks through reciprocal rank fusion, retaining exact identifier priority and FTS5 fallback. Refusals show verified related provisions separately from answer citations. Answers are exact statutory excerpts validated against the retrieved and stored text.

## Day 2 milestone

Run the existing hybrid smoke benchmark from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe scripts/benchmark_retrieval.py --method hybrid --runs 1
```

The [Day 2 milestone report](docs/DAY_2_REPORT.md) records acceptance, benchmark results, live verification and known limitations.

## One-command installation

Install Python 3.14 (with venv and pip), Node.js 24 and npm 11, then open a
terminal at the LexAI checkout. Windows was tested with these runtime versions.

### Windows PowerShell

```powershell
.\install.ps1
.\backend\.venv\Scripts\python.exe backend/create_account.py
.\start.ps1
```

If PowerShell blocks local scripts, use `powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1`
for that invocation only, and the equivalent command for `start.ps1`.

### Linux/macOS

```sh
sh install.sh
backend/.venv/bin/python backend/create_account.py
sh start.sh
```

Linux and macOS launchers are provided but runtime installation on those
platforms has yet to be verified. Availability of compatible pinned native
wheels determines whether a platform can install successfully.

The installer creates the virtual environment, installs the existing pinned
Python requirements and npm lockfile, copies the safe `.env.example` only
when `.env` is absent, initializes SQLite and FTS5, and prepares the official
corpus and CPU MiniLM index. Existing processed corpus records and compatible
vectors are reused. With no cached corpus, the existing official-source
downloader and parser run before ingestion. Provider credentials must be
supplied locally in `.env`; create the initial account once using the command
above (the password is requested interactively).

To seed a fresh checkout from a trusted existing LexAI checkout, run
`.\install.ps1 -Cache C:\path\to\LexAI` or
`sh install.sh --cache /path/to/LexAI`. Only registered raw PDFs and known
generated corpus/model/index files are copied, and existing files take
precedence. The existing database, account information, evaluation results
and credentials are excluded from the cache transfer. Cached model checksums
and index compatibility are checked during setup.

Open http://127.0.0.1:5173 when the launcher reports both servers ready.
API health is available at http://127.0.0.1:8000/health. Press Ctrl+C
in the launcher terminal to stop both servers. If setup fails, read the
reported failing command, correct the issue and rerun the installer.
Stop any existing LexAI servers before reinstalling. Ports 8000 and 5173
must be free. A cache-assisted Windows installation took 66.5 seconds
in an isolated checkout; a repeat took 7.8 seconds. Cold network installs
and Linux/macOS elapsed times remain unmeasured.

## Day 4 final acceptance (2026-12-22)

Day 4 acceptance passed against f2b913f. Backend 73 tests, frontend
typecheck/build, isolated Edge integration, SQLite and original corpus/index
integrity, and Windows installer/launcher repeat checks passed. The preserved
evaluation recorded 28/34 (82.35%) citation accuracy, 34/34 retrieval
coverage, 6/6 correct refusals, 957 ms mean latency, one verification failure
and one provider failure. Six cases failed and Q15 excerpt relevance requires
manual review. Uploads are unverified sources and OCR is unsupported.
The 66.5-second warm-cache Windows installation is measured; cold-cache
and Linux/macOS runtime remain unverified. No live evaluation was rerun.
See the [Day 4 report](docs/DAY_4_REPORT.md) for the complete audit and release-safe result.

[Evaluation artifact](evaluation/result-c3f051c0da374c589aa40812a336b693.json).
