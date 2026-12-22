# LexAI

**LexAI** is the **Cited Legal Research Assistant for Indian IT and Data Protection Law** (v1.0.0), built for the five-day Cehpoint AI Engineering Intern practical assessment.

LexAI indexes four official Indian legislation and rulebook editions in SQLite, combines keyword (FTS5/BM25) and offline CPU semantic (MiniLM ONNX) retrieval via reciprocal rank fusion, constrains LLM output strictly to retrieved evidence IDs, reconstructs verbatim statutory excerpts with clickable physical PDF page links, and refuses unsupported questions.

> **Scope and legal notice:** LexAI is a legal research prototype grounded strictly in the four preserved official PDF editions listed below. It does **not** guarantee current-law completeness, track subsequent amendments or commencement notifications automatically, or provide legal advice. Always verify the authoritative Gazette or India Code text and current commencement status before relying on an answer.

## Architecture

- **Frontend (`frontend/`)**: React, Vite, TypeScript (strict), and Tailwind CSS. Communicates with the FastAPI backend through `VITE_API_BASE_URL` (default `http://127.0.0.1:8000`). Includes login/logout, research threads, provision pinning, printable A4 research notes, searchable legal library, authenticated PDF/HTML uploads with unverified-source labels, evaluation dashboard, and usage/status view.
- **Backend (`backend/`)**: FastAPI, Pydantic Settings, SQLAlchemy, and SQLite 3.50 with foreign-key enforcement (`PRAGMA foreign_keys=ON`). Organized into `api/`, `core/`, `models/`, `schemas/`, `ingestion/`, `retrieval/`, and `services/`.
- **Retrieval (`backend/app/retrieval/`)**: Provision-level hybrid retrieval combining SQLite FTS5/BM25 and offline CPU `all-MiniLM-L6-v2` ONNX embeddings (1,471 × 384 float32 L2-normalized vectors in `data/processed/semantic.npz`) using reciprocal rank fusion (`k=60`), with explicit provision-ID priority, instrument scoping, cross-reference binding, and FTS5 fallback.
- **Citation verification (`backend/app/services/research.py`)**: Providers return only JSON status and retrieved `evidence_ids`. The backend validates IDs, checks duplicates, relevance, and authoritative metadata/offsets in SQLite, and constructs answers exclusively from exact stored excerpts. Supports one bounded repair attempt and local refusal when evidence is insufficient.
- **Providers (`backend/app/services/llm.py`)**: Supports Gemini (primary default), NVIDIA, Groq, and OpenRouter (free-tier routes). Applies a 30-second per-provider cooldown on HTTP 429, suppresses repeated HTTP 401/403 attempts within a process, falls back across configured providers, and logs sanitized usage metadata (`timestamp`, `provider`, `model`, `status`, `latency_ms`, `tokens`, `event`, `reason_code`, `http_status`) without prompts, responses, or secrets.
- **Authentication (`backend/app/services/auth.py`)**: Operator-created local accounts using salted `scrypt` password hashes and opaque expiring Bearer sessions stored as SHA-256 hashes in SQLite. The first account atomically claims legacy unowned threads; subsequent accounts receive empty private workspaces.

## Prerequisites

Tested on **Windows 11** with:
- **Python 3.14.3** (with `venv` and `pip`)
- **Node.js 24.11.0** and **npm 11.6.1**
- Optional: Git (only if cloning from source)

No GPU or PyTorch installation is required. All embeddings run on CPU via ONNX Runtime.

## Installation and startup

### One-command setup (recommended)

#### Windows PowerShell

```powershell
.\install.ps1
.\backend\.venv\Scripts\python.exe backend/create_account.py
.\start.ps1
```

If PowerShell blocks local scripts:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1
.\backend\.venv\Scripts\python.exe backend/create_account.py
powershell -NoProfile -ExecutionPolicy Bypass -File start.ps1
```

#### Linux / macOS (provided, runtime untested)

```sh
sh install.sh
backend/.venv/bin/python backend/create_account.py
sh start.sh
```

The installer:
1. Copies `.env.example` to `.env` if `.env` does not already exist (never overwrites an existing `.env`).
2. Creates `backend/.venv` and installs pinned requirements from `backend/requirements.txt`, `scripts/requirements-corpus.txt`, `scripts/requirements-parser.txt`, and `scripts/requirements-semantic.txt`.
3. Installs frontend dependencies cleanly with `npm ci --no-audit --no-fund`.
4. Reuses existing processed corpus (`data/processed/provisions.jsonl`) and compatible semantic index/model artifacts if present; otherwise downloads and parses the official PDFs.
5. Initializes SQLite (`data/lexai.sqlite3`), ingests the corpus idempotently, rebuilds FTS5 indexes, verifies/downloads the pinned MiniLM ONNX files, and builds/reuses the normalized vector index.

To seed a fresh installation from an existing trusted checkout (copying only registered public PDFs and known generated corpus/model/index files—never `.env`, databases, or credentials):

```powershell
.\install.ps1 -Cache C:\path\to\existing\LexAI
```

Open **http://127.0.0.1:5173** once the launcher prints both servers ready. API health is at **http://127.0.0.1:8000/health**. Press `Ctrl+C` in the launcher terminal to stop both servers.

### Measured installation timings

- **Warm-cache fresh Windows installation (with public corpus/model/index cache):** **66.5 s** (external wall time 66.76 s), inserting 4 documents, 229 provisions, and 1,471 chunks while reusing all 1,471 embeddings.
- **Repeat Windows installation (idempotent):** **7.0–7.8 s**, with zero inserts and zero new embeddings.
- **Cold-cache network installation** (no local pip/npm/model caches) and **Linux/macOS runtime installations** were **not** executed or timed.

### Manual setup and startup

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -r scripts/requirements-corpus.txt -r scripts/requirements-parser.txt -r scripts/requirements-semantic.txt
npm --prefix frontend ci
Copy-Item .env.example .env
.\backend\.venv\Scripts\python.exe scripts/ingest_corpus.py
.\backend\.venv\Scripts\python.exe scripts/semantic_index.py download
.\backend\.venv\Scripts\python.exe scripts/semantic_index.py build
```

Run the backend and frontend in separate terminals:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
npm --prefix frontend run dev
```

## Account creation

Accounts are created locally by the operator (no public self-signup):

```powershell
.\backend\.venv\Scripts\python.exe backend/create_account.py
```

Enter a unique username (3–64 characters) and a password (12–128 characters, entered interactively). Restart is not required. The first account claims any pre-existing unowned research threads and pins atomically.

## LLM provider configuration

Edit `.env` (copied from `.env.example`) and restart the backend after changes. **Never commit `.env` or put API keys in `VITE_` variables.**

| Variable | Purpose |
| --- | --- |
| `LEXAI_LLM_PROVIDER` | Primary provider (`gemini`, `nvidia`, `groq`, or `openrouter`). Default: `gemini`. |
| `LEXAI_LLM_MODEL` | Optional model override for the primary provider. Empty uses `gemini-4-hydrogen` for Gemini. |
| `LEXAI_LLM_BASE_URL` | Optional HTTPS endpoint override on the provider's approved host. |
| `LEXAI_LLM_FALLBACK_PROVIDERS` | Comma-separated fallback provider names in order (e.g. `nvidia`). |
| `LEXAI_LLM_FREE_QUOTA_PROVIDERS` | Explicitly opt in `nvidia` and/or `groq` after confirming free quota. |
| `LEXAI_GEMINI_KEY_SOURCE` | `environment` (default) or `dotenv` (forces root `.env` key over stale process env var). |
| `LEXAI_NVIDIA_MODEL` | e.g. `nvidia/nemotron-3.5-lightning-30b-a3b`. |
| `LEXAI_OPENROUTER_MODEL` | Free route such as `openrouter/free` or a `:free` model ID. |
| `LEXAI_GROQ_MODEL` | Explicit free-quota Groq model ID. |
| `LEXAI_LLM_TIMEOUT_SECONDS` | Per-request timeout (1–60 s, default 30). |
| `LEXAI_SESSION_SECONDS` | Bearer session TTL (default 28800 s / 8 h). |
| `GEMINI_API_KEY` / `NVIDIA_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` | Provider credentials. |

Configured research questions and selected statutory excerpts are sent to the active external LLM provider. Do not submit confidential client facts.

## Corpus and source provenance

Four core editions are parsed into **229 provisions** (169 sections, 46 rules, 13 schedules, 1 appendix) and **1,471 chunks**, alongside 15 supporting/historical Gazette and amendment PDFs registered in [data/sources.json](data/sources.json) (19 PDFs total, 19,116,836 bytes):

| Document | Edition | SHA-256 |
| --- | --- | --- |
| Information Technology Act, 2000 | India Code consolidated text as on 2025-06-27 | `003b3218fe399b293c73f6aef9ca52e5c1d080388c43fb523572c1dc5f3d529` |
| Digital Personal Data Protection Act, 2023 | India Code consolidated text as on 2025-11-19 | `dda561b9fd6420e1b99157b60f92bb0470a6154c6d559bbee3482ac255ac2c24` |
| Digital Personal Data Protection Rules, 2025 | Original Gazette G.S.R. 846(E) (English span pp. 24–41) | `eabc7d05e013144615d78ddc0e8b9c9aac1920e814f4fad38ce6560951f5aa08` |
| IT (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 | MeitY consolidation updated as on 2026-02-10 (incl. 2026-02-26 corrigendum) | `a4c1a468dab5ffa29280a8d37a10a2a0d4d2644394ce5254db5b9eb714422c9d` |

See [docs/CORPUS.md](docs/CORPUS.md) for commencement notes, draft exclusions, and Copyright Act s. 52(1)(q) redistribution guidance. Because redistribution of raw third-party/government PDFs should be verified before public distribution, the release archive provides the registry (`data/sources.json`), processed structured data (`data/processed/provisions.jsonl`, `source_notes.json`, `parsing_report.json`), and reproducible downloader (`scripts/download_corpus.py`)—see release contents for exact inclusions.

To reproduce or verify the corpus:

```powershell
.\backend\.venv\Scripts\python.exe scripts/download_corpus.py
.\backend\.venv\Scripts\python.exe scripts/download_corpus.py --check
.\backend\.venv\Scripts\python.exe scripts/parse_corpus.py
.\backend\.venv\Scripts\python.exe scripts/ingest_corpus.py
.\backend\.venv\Scripts\python.exe scripts/index_fts.py
```

## Using LexAI

1. **Sign in** with your operator-created account.
2. **Research threads**: Create, select, or rename matters; history and pins persist across reloads and stay isolated per thread and account.
3. **Ask a research question**: Submit a question in the active matter. Supported answers display exact verbatim excerpts, document edition, and clickable official PDF links (`#page=N`). Click any citation to open the full provision and pin/unpin it.
4. **Unsupported questions**: Out-of-scope queries return **Insufficient evidence** with separately labeled related provisions for further research (no answer citations).
5. **Printable research notes**: Click **Print / Save as PDF** for an A4-formatted matter report containing saved answers, refusals, citations, and pinned full provisions.
6. **Legal library & uploads**: Browse expandable documents/chapters, run FTS5 keyword searches, and upload PDF or HTML files (max 5 MiB, 200 PDF pages, 500,000 chars, 1,000 chunks). Uploaded sources require bold numbered PDF headings or semantic numbered HTML headings, reject duplicates (HTTP 409) and invalid/unparseable files (HTTP 422), are labeled **Unverified source**, and download safely as attachments via authenticated requests.
7. **Evaluation dashboard**: Inspect saved 40-question evaluation runs with per-case citations, retrieval hits, latency, and separate retrieval vs. citation accuracy metrics, or trigger a sequential run.
8. **Usage and status**: Inspect configured providers and the latest 500 sanitized request/research outcome records.

## Evaluation and tests

Run offline tests and frontend build:

```powershell
Push-Location backend; .\.venv\Scripts\python.exe -m pytest -q; Pop-Location
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

Run retrieval smoke benchmarks (offline):

```powershell
.\backend\.venv\Scripts\python.exe scripts/benchmark_retrieval.py --method fts5 --runs 5
.\backend\.venv\Scripts\python.exe scripts/benchmark_retrieval.py --method hybrid --runs 1
```

Run the 40-question live evaluation (34 answerable + 6 refusal cases in `data/evaluation/questions.json`):

```powershell
Push-Location backend
.\.venv\Scripts\python.exe evaluate_local.py
# To resume an interrupted run:
.\.venv\Scripts\python.exe evaluate_local.py --resume ..\data\evaluation\result-<id>.json
Pop-Location
```

Final v1.0.0 live evaluation (`evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json`): **31/34 (91.18%) citation accuracy**, **34/34 (100%) retrieval coverage**, **6/6 (100%) correct refusals**, **1 false refusal** (`Q05`), **1 verification failure** (`Q31`), **0 provider failures**, **864 ms mean latency**. Historical v0.4.0 baseline (`evaluation/result-c3f051c0da374c589aa40812a336b693.json`): **28/34 (82.35%)**.

## Troubleshooting

- **Ports 8000 or 5173 already in use**: Stop any existing LexAI terminal or process before running `start.ps1`.
- **Gemini HTTP 401/403**: Check for a stale process-level `GEMINI_API_KEY`; set `LEXAI_GEMINI_KEY_SOURCE=dotenv` in `.env` and restart the backend.
- **Gemini HTTP 429 rate limits**: LexAI applies a 30-second cooldown and automatically continues to configured fallback providers (e.g., `nvidia`).
- **PDF upload returns HTTP 422**: The parser supports textual PDFs with bold numbered statutory headings and legal HTML with numbered headings. Image-only scanned PDFs (OCR) are unsupported.
- **Database or index error**: Ensure `data/lexai.sqlite3` exists and run `scripts/ingest_corpus.py`, `scripts/index_fts.py`, and `scripts/semantic_index.py build`.
- **PowerShell script policy block**: Run with `powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1` (or `start.ps1`).
- **`/usage` view columns**: The UI table shows Timestamp, Provider, Model, Status, Latency, and Tokens; fine-grained `reason_code`, `event`, and `http_status` are available in the authenticated `GET /usage` JSON response and `data/lexai.usage.log`.

## Uninstallation

Stop the servers (`Ctrl+C`), then delete the LexAI directory. No global system packages, background services, or registry entries are installed. If you created a separate database or cache outside the project folder, remove it separately.

## Known limitations

- Grounded strictly in the four preserved official PDF editions; does not establish live current-law enforceability or staged commencement dates (e.g., DPDP Act/Rules staggered commencement).
- Extractive answers quote verbatim stored provisions; paraphrased synthesis is intentionally disallowed to preserve deterministic verification.
- In the final 40-question live evaluation, three cases remained non-correct: `Q05` (false refusal by NVIDIA despite IT Act s. 9 retrieved), `Q22` (exact `section:15` plus extra `section:28`), and `Q31` (verification failure `irrelevant_or_insufficient_selection`).
- Uploaded documents are shared across authenticated local accounts as **unverified** sources; OCR for scanned PDFs and arbitrary non-statutory layouts are unsupported.
- Single-node local loopback deployment; no multi-tenant TLS/proxy configuration is bundled.
- Cold-cache network installation and Linux/macOS runtime execution have not been verified on actual target systems.
- Browser default `favicon.ico` requests return HTTP 404 (cosmetic).
- No live answer streaming or percentage upload progress bar.

## Documentation index

- [Day 5 final report](docs/DAY_5_REPORT.md)
- [Demo handover (for video/demo walkthrough)](docs/DEMO_HANDOVER.md)
- [Agent-assisted legal source audit](docs/MANUAL_REVIEW.md)
- [Test results](docs/TEST_RESULTS.md)
- [Progress log](docs/PROGRESS.md)
- [Handover notes](docs/HANDOVER.md)
- [Corpus sources & provenance](docs/CORPUS.md)
- [Local settings & accounts](docs/LOCAL_SETTINGS.md)
- [Changelog](CHANGELOG.md)
