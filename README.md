# LexAI — Cited Legal Research Assistant for Indian IT and Data Protection Law

**Version:** `v1.0.0`  
**Developer:** Pushkar Chhokar  
**Release Date:** 23 December 2026  

LexAI is a locally installable legal research assistant built for practitioners, researchers, and evaluators working with Indian information technology and personal data protection legislation. Standard LLM chat tools often fabricate statutory citations or blend provisions across versions. LexAI addresses this by indexing four official Indian statutory and rulebook editions in SQLite, retrieving relevant provisions with hybrid keyword and semantic search, constraining LLM output strictly to retrieved evidence IDs, and returning verbatim statutory text with clickable physical PDF page links—or refusing when evidence is insufficient.

> **Legal Notice:** LexAI is a legal research prototype grounded strictly in the four preserved official PDF editions listed in Section 8. It does not guarantee current-law completeness, automatically track subsequent amendments or commencement notifications, or provide personalized legal advice. Always verify the authoritative Gazette or India Code text and current commencement status before relying on an answer.

---

## Key Features

- **Legal document library:** Browse four indexed core statutory and rulebook editions organized by document, part/chapter, and provision, with exact section and rule lookups.
- **Section navigation and keyword search:** Search indexed titles, legal identifiers, headings, and provision text via SQLite FTS5/BM25.
- **Hybrid keyword and semantic retrieval:** Combines SQLite FTS5/BM25 and offline CPU `all-MiniLM-L6-v2` ONNX embeddings using Reciprocal Rank Fusion (`k=60`), with exact provision-ID priority and FTS5 fallback.
- **Authoritative citation validation:** Providers return only JSON status and retrieved evidence IDs. The backend verifies every ID, offset, heading, edition, SHA-256 hash, and physical PDF page bound against SQLite and renders exact stored excerpts.
- **Evidence-based refusal:** Unsupported, out-of-scope, ambiguous, or false-premise queries return **Insufficient evidence** with separately labeled related provisions for further research (no fabricated answer citations).
- **Research threads:** Create, select, rename, and persist isolated research matters with saved answers, refusals, and citations per account.
- **Provision pinning:** Pin and unpin full statutory provisions inside individual research matters.
- **Printable research notes:** Export matter-specific A4 reports containing saved answers, refusals, citations, source links, and pinned full provisions via **Print / Save as PDF** (browser native print).
- **PDF and HTML uploads:** Upload textual PDF or HTML documents (up to 5 MiB, 200 PDF pages, 500,000 extracted characters, 1,000 chunks). Uploaded files are indexed transactionally with embeddings, labeled **Unverified source**, checked for duplicate SHA-256 content (HTTP 409), and downloadable safely as attachments through authenticated requests.
- **Local authentication:** Operator-created accounts with salted `scrypt` password hashes and opaque expiring Bearer sessions stored as SHA-256 hashes in SQLite.
- **Evaluation dashboard:** Inspect saved 40-question evaluation runs with independent retrieval coverage, exact citation-set accuracy, refusal rate, latency, and per-case outcomes, or trigger a sequential run.
- **Usage and latency logging:** Inspect configured providers and the latest 500 sanitized request/outcome records (`timestamp`, `provider`, `model`, `status`, `latency_ms`, `tokens`; fine-grained `reason_code`, `event`, and `http_status` are recorded in `GET /usage` JSON and `data/lexai.usage.log` without prompts, responses, or secrets).

---

## Architecture

```text
Official PDF/HTML sources
    -> Section parsing and chunking (PyMuPDF / BeautifulSoup)
    -> SQLite FTS5/BM25 + all-MiniLM-L6-v2 ONNX embeddings (CPU, offline)
    -> Reciprocal Rank Fusion (k=60) + exact identifier priority
    -> Evidence sufficiency checking
    -> LLM evidence selection (configured hosted provider + fallback)
    -> Authoritative citation validation (SQLite offsets, hashes, page bounds)
    -> Verbatim cited answer (with #page=N link) or safe refusal
```

- **FastAPI backend (`backend/`):** Modular packages under `api/`, `core/`, `models/`, `schemas/`, `ingestion/`, `retrieval/`, and `services/`. Enforces explicit CORS origins (`LEXAI_CORS_ORIGINS`), structured stderr logging, and normalized error envelopes.
- **React and TypeScript frontend (`frontend/`):** React 19, Vite 8, strict TypeScript, and Tailwind CSS 4. Reads its backend URL from `VITE_API_BASE_URL` (default `http://127.0.0.1:8000`). Supports desktop and mobile (`390 px`) viewports.
- **SQLite database (`data/lexai.sqlite3`):** SQLAlchemy ORM with `PRAGMA foreign_keys=ON` on every connection, FTS5 full-text projections (`Porter` + `unicode61`), composite foreign-key constraints tying citations to owning provisions/chunks, and transactional corpus/upload ingestion.
- **Local semantic retrieval:** Runs `all-MiniLM-L6-v2` ONNX on CPU via ONNX Runtime (2 inference threads, 16-record batches, 256-token truncation, L2-normalized float32 vectors in `data/processed/semantic.npz`). No GPU or PyTorch required.
- **Configurable hosted LLM providers & fallback:** Supports Gemini (default primary), NVIDIA, Groq, and OpenRouter (free routes). Enforces a 30-second cooldown per provider on HTTP 429, suppresses repeated HTTP 401/403 attempts within a process, validates HTTPS endpoints against approved provider hosts, and falls back across configured providers in order.

---

## System Requirements

### Tested environment
- **Operating system:** Windows 11 (installation, startup, backend tests, frontend build, live browser verification, and clean-extraction smoke test verified).
- **Python:** `3.14.3` with `venv` and `pip` available on `PATH` as `python`.
- **Node.js / npm:** Node.js `24.11.0` and npm `11.6.1`.
- **Hardware:** Developed and verified on CPU-only execution (no GPU required; PyTorch is not used). Verified on an 8 GB RAM Windows 11 machine.

### Unverified environments
- **Linux / macOS:** Shell scripts (`install.sh`, `start.sh`) are included for convenience but have **not** been executed or timed on Linux or macOS.

### Network & storage notes
- **Internet access during installation:** Required on a fresh machine to install Python/npm packages and download the pinned MiniLM ONNX model (`~86.7 MiB` for `model.onnx` and `tokenizer.json`). Structured parsed corpus data (`data/processed/provisions.jsonl`, `semantic.npz`, `source_notes.json`, `parsing_report.json`), `data/processed/minilm/manifest.json`, the source registry (`data/sources.json`), and the saved final evaluation (`data/evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json`) are included in the repository and its **Code > Download ZIP** archive; the 19 raw official PDFs (`~18.2 MiB`) and MiniLM weights/tokenizer are **not** bundled and are fetched from their official URLs (`scripts/download_corpus.py` / `install.ps1`).
- **Internet access during live research:** Required to call your configured hosted LLM provider (local retrieval, embeddings, library browsing, evaluation inspection, and local insufficient-evidence refusals work offline).
- **API credentials:** Required only for live LLM answer generation and live evaluation runs. No API keys are included in this release.
- **Disk usage (approximate, measured locally):** Release ZIP ~2.5 MiB; installed `backend/.venv` ~312 MiB; `frontend/node_modules` ~95 MiB; `data/processed/` (incl. MiniLM model) ~91 MiB; `data/lexai.sqlite3` ~8 MiB.

---

## Quick Start and Installation

Target setup time from a fresh extracted archive with Python, Node.js, and internet access is under 15 minutes (actual measured timings are listed below).

### 1. Download or extract the repository
Download the repository from GitHub (**Code > Download ZIP** at `https://github.com/pushkarsingh26/LexAI`) and extract it to a local folder (for example `C:\LexAI\LexAI-main`), or clone it with `git clone https://github.com/pushkarsingh26/LexAI.git`. Open a terminal inside the root folder (the folder containing `install.ps1`, `start.ps1`, `backend/`, and `frontend/`).

### 2. Install dependencies, database, corpus, and embeddings

#### Windows PowerShell
```powershell
.\install.ps1
```
If PowerShell blocks local script execution:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1
```

#### Linux / macOS (provided, runtime untested)
```sh
sh install.sh
```

What the installer does automatically:
1. Copies `.env.example` to `.env` if `.env` does not already exist (never overwrites an existing `.env`).
2. Creates `backend/.venv` and installs exact pinned dependencies from `backend/requirements.txt`, `scripts/requirements-corpus.txt`, `scripts/requirements-parser.txt`, and `scripts/requirements-semantic.txt`.
3. Installs frontend dependencies cleanly with `npm ci --no-audit --no-fund`.
4. Reuses the bundled `data/processed/provisions.jsonl` if present; otherwise downloads and parses the official PDFs listed in `data/sources.json`.
5. Initializes `data/lexai.sqlite3`, ingests the 4 core legal documents (229 provisions, 1,471 chunks) idempotently, and rebuilds SQLite FTS5 indexes.
6. Downloads and SHA-256-verifies the pinned `all-MiniLM-L6-v2` ONNX model files (`model.onnx`, `tokenizer.json`) into `data/processed/minilm/` if absent.
7. Builds or reuses the normalized vector index (`data/processed/semantic.npz`).

To optionally seed a fresh install from an existing trusted LexAI checkout (copying only registered public PDFs and known corpus/model/index files—never `.env`, databases, or credentials):
```powershell
.\install.ps1 -Cache C:\path\to\existing\LexAI
```

### 3. Configure an LLM API key
Open the generated `.env` file in the root folder and set at least one supported provider API key (see [Model Configuration](#model-configuration)). Skip this step if you only want to browse the legal library, inspect saved evaluation results, or test local refusals.

### 4. Create the first operator account
LexAI has no public self-signup and ships with no default account or database. Create your local account once from the extracted root directory:

#### Windows PowerShell
```powershell
.\backend\.venv\Scripts\python.exe backend/create_account.py
```

#### Linux / macOS (runtime untested)
```sh
backend/.venv/bin/python backend/create_account.py
```

Enter a unique username (3–64 characters) and a password (12–128 characters, typed hidden). The first account atomically claims any pre-existing unowned threads; subsequent accounts start with empty private workspaces.

### 5. Start the application

#### Windows PowerShell
```powershell
.\start.ps1
```
(Or with policy bypass: `powershell -NoProfile -ExecutionPolicy Bypass -File start.ps1`)

#### Linux / macOS (runtime untested)
```sh
sh start.sh
```

Wait until the launcher prints:
```text
LexAI starting at http://127.0.0.1:5173. API: http://127.0.0.1:8000. Press Ctrl+C to stop.
```

### 6. Verify startup and stop the application
- **Frontend UI:** Open `http://127.0.0.1:5173` and confirm the header displays **Backend connected**.
- **Backend health endpoint:** Open `http://127.0.0.1:8000/health` (expected response: `{"status":"ok","database":"ok"}`).
- **Stop both servers:** Press `Ctrl+C` in the launcher terminal.

### Measured installation timings
- **Isolated fresh Windows extraction (warm pip/npm caches, fresh venv, `npm ci`, SQLite ingest, MiniLM download/verify, 1,471 vectors reused):** Recorded **75.2 s** (v1.0.0 original release check) and updated timing for this packaged ZIP is documented in the release verification notes.
- **Repeat Windows installation (idempotent):** **7.0–7.8 s** (0 inserts, 0 new embeddings).
- **Cold-cache network installation** (no local pip/npm/model caches) and **Linux/macOS runtime installations** were **not** executed or timed.

---

## Model Configuration

Edit `.env` (created from `.env.example`) and restart the backend after changes. **Never commit `.env` or expose API keys in `VITE_` variables.**

| Environment variable | Default / Allowed values | Purpose |
| --- | --- | --- |
| `LEXAI_LLM_PROVIDER` | `gemini` (`gemini`, `nvidia`, `groq`, `openrouter`) | Primary LLM provider. |
| `LEXAI_LLM_MODEL` | Empty (Gemini defaults to `gemini-4-hydrogen`) | Optional model override for the primary provider. |
| `LEXAI_LLM_BASE_URL` | Empty (provider default HTTPS endpoint) | Optional HTTPS endpoint override; restricted to the provider's official hostname (no credentials, query, or fragment allowed). |
| `LEXAI_LLM_FALLBACK_PROVIDERS` | Empty (comma-separated, e.g. `nvidia,openrouter`) | Ordered fallback providers attempted when the primary fails. |
| `LEXAI_LLM_FREE_QUOTA_PROVIDERS` | Empty (comma-separated, e.g. `nvidia,groq`) | Required explicit opt-in before enabling `nvidia` or `groq` (confirm free account quota first). |
| `LEXAI_GEMINI_KEY_SOURCE` | `environment` (`environment` or `dotenv`) | Set to `dotenv` if an unrelated process-level `GEMINI_API_KEY` overrides your root `.env`. |
| `LEXAI_NVIDIA_MODEL` | Empty (e.g. `nvidia/nemotron-3.5-lightning-30b-a3b`) | Model ID when using NVIDIA. |
| `LEXAI_GROQ_MODEL` | Empty | Explicit free-quota model ID when using Groq. |
| `LEXAI_OPENROUTER_MODEL` | `openrouter/free` | Free OpenRouter route (`openrouter/free` or model ending in `:free`). |
| `LEXAI_LLM_TIMEOUT_SECONDS` | `30` (range `1`–`60`) | Per-request HTTP timeout in seconds. |
| `LEXAI_RETRIEVAL_LIMIT` | `4` (range `1`–`8`) | Maximum candidate provisions sent to the provider. |
| `LEXAI_RETRIEVAL_CHARS_PER_PROVISION` | `3200` (range `500`–`6000`) | Character cap per provision excerpt sent to the provider. |
| `LEXAI_SESSION_SECONDS` | `28800` (8 h; range `60`–`604800`) | Bearer session expiration TTL. |
| `LEXAI_DATABASE_PATH` | `data/lexai.sqlite3` | Relative SQLite database path from project root. |
| `LEXAI_CORS_ORIGINS` | `["http://localhost:5173","http://127.0.0.1:5173"]` | Explicit allowed browser origins (`*` is rejected). |
| `LEXAI_LOG_LEVEL` | `INFO` (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`) | Server stderr log level. |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Public API base URL compiled/read by the frontend. |
| `GEMINI_API_KEY` | Empty | Gemini API credential (placeholder: `your-gemini-api-key`). |
| `NVIDIA_API_KEY` | Empty | NVIDIA API credential (placeholder: `your-nvidia-api-key`). |
| `GROQ_API_KEY` | Empty | Groq API credential (placeholder: `your-groq-api-key`). |
| `OPENROUTER_API_KEY` | Empty | OpenRouter API credential (placeholder: `your-openrouter-api-key`). |

### Provider restrictions and fallback behavior
- **Gemini:** Approved host `generativelanguage.googleapis.com`; allowed free-tier model IDs in code are `gemini-4-hydrogen`, `gemini-3.5-flash-lite`, and `gemini-3.1-flash-lite`.
- **NVIDIA:** Approved host `integrate.api.nvidia.com`; requires `nvidia` in `LEXAI_LLM_FREE_QUOTA_PROVIDERS` and `LEXAI_NVIDIA_MODEL` set.
- **Groq:** Approved host `api.groq.com`; requires `groq` in `LEXAI_LLM_FREE_QUOTA_PROVIDERS` and `LEXAI_GROQ_MODEL` set.
- **OpenRouter:** Approved host `openrouter.ai`; restricted to `openrouter/free` or `:free` models.
- **Rate-limit and error handling:** HTTP `429` activates a 30-second per-provider cooldown and automatically falls through to the next configured fallback provider. HTTP `401`/`403` suppresses repeated calls to that provider until the backend restarts. Requests with redirects are disabled (`follow_redirects=False`).

See [docs/LOCAL_SETTINGS.md](docs/LOCAL_SETTINGS.md) for additional operator configuration notes.

---

## Using LexAI

1. **Logging in:** Open `http://127.0.0.1:5173`, enter your operator-created username and password, and click **Sign in**. Use **Sign out** in the top navigation to revoke the session.
2. **Creating a research matter:** On **Research threads**, enter a matter title and create it. Switch between matters or rename the active matter; each matter isolates its own history and pins.
3. **Asking a legal question:** Enter a question in the active matter and submit. Supported answers quote verbatim stored excerpts alongside edition metadata.
4. **Opening and verifying a citation:** Click any returned citation to open the full statutory provision reader, then click the official source link (`#page=N`) to open the exact physical PDF page in your browser.
5. **Handling insufficient-evidence responses:** Out-of-scope, missing-identifier, or false-premise questions return **Insufficient evidence** with separately labeled related provisions (never persisted as answer citations).
6. **Browsing the legal library:** Select **Legal library** to expand documents, chapters/parts, and provisions, or run FTS5 keyword searches (e.g., `66C`).
7. **Uploading PDF or HTML documents:** Inside **Legal library**, upload textual PDF or HTML files (max 5 MiB). Uploaded sources require bold numbered PDF headings or semantic numbered HTML headings. Valid uploads are labeled **Unverified source**, indexed into search, and downloadable as attachments through authenticated requests. Duplicate content returns HTTP 409; invalid or unparseable files return HTTP 422.
8. **Pinning legal provisions:** Open any provision from a citation or the library and click **Pin provision** (or **Unpin provision**). Pins are scoped to the active research matter.
9. **Reviewing saved research history:** Reload the browser or switch matters to restore saved questions, answers, refusals, citations, and pinned provisions from SQLite.
10. **Printing or exporting research notes:** Click **Print / Save as PDF** inside a research matter to open the A4-formatted printable report containing saved answers, refusals, excerpts, source URLs, and full pinned provisions.
11. **Running the evaluation:** Select **Evaluation** to inspect the pre-bundled `v1.0.0` 40-question results immediately without API usage, or click **Run 40 questions** to start a new sequential live evaluation (requires configured LLM credentials).
12. **Viewing usage and latency:** Select **Usage** to view configured providers and the latest 500 sanitized request/outcome records (including latency and supplied token counts).

### Verified example questions

| Example question | Expected behavior | Expected citation / outcome |
| --- | --- | --- |
| `What is identity theft under the Information Technology Act, 2000?` | Cited answer quoting exact statutory text | `it-act-2000:section:66C` (IT Act 2000, PDF p. 26) |
| `Under the DPDP Act, how easy must withdrawing consent be relative to granting it?` | Cited answer quoting operative subsection | `dpdp-act-2023:section:6` (`6(4)`, DPDP Act 2023, PDF p. 9) |
| `What is the deadline for filing a Canadian personal income tax return?` | Safe local refusal (**Insufficient evidence**) | Zero answer citations; related suggestions displayed separately |

---

## Legal Corpus and Source Provenance

LexAI registers **19 official PDFs** (`19,116,836` bytes total when downloaded) in [data/sources.json](data/sources.json) and indexes **4 core legal documents** into **229 provisions** (169 sections, 46 rules, 13 schedules, 1 appendix) and **1,471 chunks** (verified across `data/processed/provisions.jsonl`, `data/processed/semantic.npz`, and SQLite):

| Core document | Loaded edition | Source SHA-256 | Official PDF |
| --- | --- | --- | --- |
| Information Technology Act, 2000 | India Code consolidated text as on 2025-06-27 | `003b3218fe399b293c73f6aef9ca52e5c1d080388c43fb523572c1dc5f3d529` | [India Code PDF](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content) |
| Digital Personal Data Protection Act, 2023 | India Code consolidated text as on 2025-11-19 | `dda561b9fd6420e1b99157b60f92bb0470a6154c6d559bbee3482ac255ac2c24` | [India Code PDF](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content) |
| Digital Personal Data Protection Rules, 2025 | Original Gazette G.S.R. 846(E) (English span pp. 24–41) | `eabc7d05e013144615d78ddc0e8b9c9aac1920e814f4fad38ce6560951f5aa08` | [MeitY PDF](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf) |
| IT (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 | MeitY consolidation updated as on 2026-02-10 (incl. 2026-02-26 corrigendum) | `a4c1a468dab5ffa29280a8d37a10a2a0d4d2644394ce5254db5b9eb714422c9d` | [MeitY PDF](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf) |

- **Official vs. uploaded sources:** Core indexed editions are marked `verified` with official source URLs and SHA-256 hashes. Reviewer-uploaded PDF/HTML files are marked **Unverified source** (`user-uploaded`).
- **Acquiring & verifying raw PDFs locally:** Raw PDFs are omitted from the repository and ZIP archive pending explicit redistribution review under Copyright Act s. 52(1)(q) (see [docs/CORPUS.md](docs/CORPUS.md)). To download and hash-verify all 19 registered PDFs and re-parse them locally:
  ```powershell
  .\backend\.venv\Scripts\python.exe scripts/download_corpus.py
  .\backend\.venv\Scripts\python.exe scripts/download_corpus.py --check
  .\backend\.venv\Scripts\python.exe scripts/parse_corpus.py
  .\backend\.venv\Scripts\python.exe scripts/ingest_corpus.py
  .\backend\.venv\Scripts\python.exe scripts/index_fts.py
  ```
- **Edition & commencement limitations:** Loaded editions are point-in-time snapshots. Staged commencement notifications (such as DPDP Act/Rules phased commencement and DPDP s. 44(2) impact on the IT Act) are not resolved dynamically at query time.

---

## Evaluation and Testing

### Final `v1.0.0` benchmark results (actual recorded artifact)
Source artifact: [evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json](evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json) (also loaded in `data/evaluation/` so the **Evaluation** dashboard displays it immediately without spending API credits).

Ground-truth dataset: [data/evaluation/questions.json](data/evaluation/questions.json) (**40 questions**: **34 answerable** + **6 unsupported refusal cases**; unchanged SHA-256 `070a22cbff078a07a7d358507d4fa76484bd6f206b512010d1df563c89963d97`).

| Metric | `v0.4.0` baseline | `v1.0.0` final | Requirement |
| --- | ---: | ---: | --- |
| Completed questions | 40 / 40 | **40 / 40** | 40 |
| Exact citation-set accuracy (denominator: **34** answerable) | 28/34 (82.35%) | **31/34 (91.18%)** | ≥ 80% |
| Retrieval coverage (denominator: **34** answerable) | 34/34 (100.0%) | **34/34 (100.0%)** | — |
| Correct refusal rate (denominator: **6** refusal cases) | 6/6 (100.0%) | **6/6 (100.0%)** | — |
| False refusals | 2 | **1** (`Q05`) | — |
| Verification failures | 1 | **1** (`Q31`) | — |
| Terminal provider failures | 1 | **0** | — |
| Mean latency | 957 ms | **864 ms** | — |

- **Denominator & scope note:** Citation accuracy (`31/34 = 91.18%`) uses the fixed denominator of all 34 answerable questions (so false refusals and verification/provider failures count as incorrect). Exact citation-set matching does **not** by itself prove complete legal answer correctness or current-law applicability.
- **Three non-correct answerable cases:** `Q05` (false refusal by NVIDIA despite IT Act s. 9 retrieved), `Q22` (exact `dpdp-act-2023:section:15` plus extra supplemental `dpdp-act-2023:section:28`), and `Q31` (verification failure: `irrelevant_or_insufficient_selection`).
- **20-case agent-assisted official PDF audit:** 19 PASS, 0 PARTIAL, 1 FAIL (`Q31`), 0 citation path errors across 18 verified citations (`pdf_token_cov=1.0000`). Note that this audit and the 23/23 live browser checks were **agent-assisted automated checks**, not human manual review.
- **Automated verification:** 122 passing backend pytest tests, strict TypeScript typecheck, Vite production build, and 23/23 passing live Edge browser checks across all 15 functional areas (zero console/page errors, `390 px` mobile responsive).

See [docs/EVALUATION.md](docs/EVALUATION.md) for the complete methodology, baseline comparison, audit table, and test breakdown.

### Commands to run tests, builds, and evaluation

Run offline checks without consuming API credits:
```powershell
Push-Location backend; .\.venv\Scripts\python.exe -m pytest -q; Pop-Location
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

Run offline retrieval smoke benchmarks:
```powershell
.\backend\.venv\Scripts\python.exe scripts/benchmark_retrieval.py --method fts5 --runs 5
.\backend\.venv\Scripts\python.exe scripts/benchmark_retrieval.py --method hybrid --runs 1
```

Re-run the live 40-question evaluation (optional; consumes configured LLM provider quota):
```powershell
Push-Location backend
.\.venv\Scripts\python.exe evaluate_local.py
# Resume an interrupted run:
.\.venv\Scripts\python.exe evaluate_local.py --resume ..\data\evaluation\result-<id>.json
Pop-Location
```

To inspect saved evaluation results without calling any LLM API, either open the **Evaluation** tab after logging in or read [evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json](evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json) directly.

---

## Troubleshooting

- **Missing Python or Node.js:** Install Python 3.x (with `venv`/`pip`) and Node.js LTS/24 (with `npm`), reopen your terminal so `PATH` updates, and re-run `.\install.ps1`.
- **PowerShell execution policy blocks `.ps1` scripts:** Run `powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1` (and the same pattern for `start.ps1`).
- **Dependency installation failures:** Confirm internet access and re-run `.\install.ps1`. The installer uses bounded retries and leaves existing `.env` and SQLite data untouched.
- **Missing or invalid API keys (HTTP 401/403):** Verify your key in `.env`. If an unrelated process-level `GEMINI_API_KEY` overrides `.env`, set `LEXAI_GEMINI_KEY_SOURCE=dotenv` in `.env` and restart the backend.
- **Provider rate limits (HTTP 429):** LexAI applies a 30-second per-provider cooldown and automatically attempts configured fallback providers (e.g., `nvidia` with `LEXAI_LLM_FREE_QUOTA_PROVIDERS=nvidia` and `LEXAI_NVIDIA_MODEL` set).
- **Provider unavailable / terminal failure:** Check network access, provider status, and `GET /usage` (or `data/lexai.usage.log`) for sanitized `reason_code` and `http_status` diagnostics.
- **Corpus download failures:** Verify access to `indiacode.gov.in` and `www.meity.gov.in`. Re-run `scripts/download_corpus.py` (which verifies SHA-256 checksums and resumes missing files). Note that the bundled `data/processed/provisions.jsonl` lets the installer initialize SQLite without downloading raw PDFs.
- **Embedding model download failures:** Confirm access to `huggingface.co` and re-run `.\backend\.venv\Scripts\python.exe scripts/semantic_index.py download` followed by `build`.
- **Occupied ports (`8000` or `5173`):** Stop any previously running LexAI terminal or process using port `8000` or `5173` (`--strictPort` is enabled on Vite).
- **Backend unavailable status in UI:** Check the launcher terminal for backend startup errors, confirm `http://127.0.0.1:8000/health` returns `{"status":"ok","database":"ok"}`, and ensure `VITE_API_BASE_URL` matches the backend address and is allowed by `LEXAI_CORS_ORIGINS`.
- **Authentication problems:** Ensure you created an account with `backend/create_account.py` (usernames 3–64 chars, passwords 12–128 chars). Sessions expire after `LEXAI_SESSION_SECONDS` (default 8 h) and are cleared on sign-out.
- **Unsupported document upload formats (HTTP 422):** Only textual PDFs (bold numbered statutory headings) and semantic HTML (numbered headings) are accepted, within 5 MiB / 200 PDF pages / 500,000 chars / 1,000 chunks. Scanned image-only PDFs (OCR) are unsupported.
- **Duplicate upload rejected (HTTP 409):** LexAI deduplicates uploads by SHA-256 content hash; rename or re-uploading identical bytes is rejected by design.

---

## Uninstallation

LexAI does not install global system services, background daemons, or Windows registry entries.

1. Stop the running backend and frontend servers (`Ctrl+C` in the launcher terminal).
2. If you want to keep your research history, copy `data/lexai.sqlite3` (and optionally `data/lexai.usage.log` or printed PDF exports) to a backup location first.
3. When you explicitly choose to remove LexAI, delete the extracted `LexAI-v1.0.0` directory (this also removes its isolated `backend/.venv`, `frontend/node_modules`, SQLite DB, and `data/processed/minilm/` model cache).
4. Optional user caches created by `pip` or `npm` may be cleaned separately only if you want to reclaim disk space. Do **not** remove your system Python or Node.js installations if other tools depend on them.

---

## Security and Limitations

- **No credentials bundled:** No `.env`, API keys, tokens, passwords, private databases, or personal research threads are included in this release archive.
- **Local auth and storage:** User accounts, hashed passwords (`scrypt`), hashed Bearer tokens, research history, and uploaded files are stored locally in SQLite on loopback (`127.0.0.1`). No multi-tenant TLS/reverse-proxy hardening is bundled.
- **Hosted LLM data flow:** Research questions and selected statutory excerpts are sent to your configured external LLM provider during live generation. Do not submit confidential client facts.
- **Unverified uploads:** User-uploaded PDF and HTML documents are labeled **Unverified source** and are visible across authenticated local accounts. Uploaded source downloads are served as `application/octet-stream` attachments with `X-Content-Type-Options: nosniff` and `Content-Security-Policy: sandbox; default-src 'none'`.
- **Unsupported inputs:** Scanned image-only PDFs requiring OCR and arbitrary non-statutory document layouts are outside scope.
- **Legal scope:** Loaded statutory editions are point-in-time snapshots without live amendment tracking or judicial case law. LexAI does not provide legal advice.
- **Operational scope:** Not security-certified for internet-facing production deployment. Cold-cache network installation and Linux/macOS runtime execution have not been tested on actual target systems.
- **Minor UI notes:** Browser default `favicon.ico` returns HTTP 404 (cosmetic). Live answer streaming and percentage upload progress bars are not implemented.

---

## Project Structure

```text
LexAI-v1.0.0/
  .env.example
  .gitignore
  CHANGELOG.md
  README.md
  install.ps1
  install.sh
  start.ps1
  start.sh
  backend/
    create_account.py
    evaluate_local.py
    requirements.txt
    app/
      main.py
      api/          (auth, evaluation, health, knowledge, research, threads, upload)
      core/         (config, database, errors, logging)
      ingestion/    (legal_parser, legal_sources, store_corpus, upload)
      models/       (auth, knowledge)
      retrieval/    (evidence, fts, hybrid, index, legal, semantic)
      schemas/      (health, knowledge, research, threads)
      services/     (auth, evaluation, knowledge, llm, research, threads)
    tests/          (12 pytest suites covering 122 tests)
  data/
    sources.json
    evaluation/
      questions.json
      result-67fb5edc5aec43a9a36263649e76ded4.json
    processed/
      minilm/manifest.json
      parsing_report.json
      provisions.jsonl
      semantic.npz
      source_notes.json
    raw/.gitkeep
  docs/
    CORPUS.md
    EVALUATION.md
    LOCAL_SETTINGS.md
  evaluation/
    result-67fb5edc5aec43a9a36263649e76ded4.json
    result-c3f051c0da374c589aa40812a336b693.json
    retrieval_smoke.json
    semantic_smoke.json
  frontend/
    index.html
    package.json
    package-lock.json
    tsconfig.json
    vite.config.ts
    src/            (AccountWorkspace, App, Library, PrintableNote, Research, SourceLink, Workspace, api, main, styles)
  scripts/
    benchmark_retrieval.py
    download_corpus.py
    index_fts.py
    ingest_corpus.py
    parse_corpus.py
    requirements-corpus.txt
    requirements-parser.txt
    requirements-semantic.txt
    semantic_index.py
    setup_lexai.py
    test_download_corpus.py
```

---

## Release Information

- **Version:** `v1.0.0` (annotated Git tag `v1.0.0`, commit `8f51f35ca6b576a692e3816e6bfda012692295f9`; packaging-only documentation and archive cleanup performed on 2026-12-23 without altering application source code, UI, architecture, or evaluation ground truth).
- **Developer:** Pushkar Chhokar
- **Release Date:** 23 December 2026
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)
- **Evaluation Results & Audit Summary:** [docs/EVALUATION.md](docs/EVALUATION.md) and [evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json](evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json)
- **Legal Source Documentation:** [docs/CORPUS.md](docs/CORPUS.md) and [data/sources.json](data/sources.json)
- **Model & Account Reference:** [docs/LOCAL_SETTINGS.md](docs/LOCAL_SETTINGS.md)
