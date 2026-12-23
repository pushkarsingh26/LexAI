# Changelog

All notable changes to LexAI are documented here. Dates and results reflect actual recorded milestones.

## 1.0.0 (2026-12-22; reviewer submission packaged 2026-12-23)

- **Packaging-only updates (2026-12-23):** No changes to application source code, UI, architecture, dependencies, corpus data, or evaluation ground truth. Rewrote `README.md` for standalone reviewer installation and usage, added concise reviewer-facing `docs/EVALUATION.md`, moved internal development logs and historical records to a private archive, and rebuilt the clean allowlisted `LexAI-v1.0.0.zip` excluding `.git`, internal instructions, development diaries, and local runtime files. Included the final `v1.0.0` evaluation JSON under `data/evaluation/` so the Evaluation dashboard displays verified results immediately on first launch.
- **Evidence selection & cross-reference fixes:** Prioritized directly responsive statutory subsections, eligibility/exception retention, and separation of distinct legal regimes (`Q15`, `Q19`, `Q29`). Resolved statutory definition lookup and cross-instrument reference binding without introducing false positives (`Q27`, `Q32`).
- **Sanitized diagnostics:** Added controlled provider and verification failure reason codes (`reason_code`, `event`, `http_status`) to usage logging, `GET /usage`, and evaluation failure rows without logging prompts, responses, or secrets.
- **Final 40-question live evaluation (`evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json`):** **31/34 (91.18%) exact citation-set accuracy** (up from 82.35% in `v0.4.0`), **34/34 (100%) retrieval coverage**, **6/6 (100%) correct refusals**, **0 terminal provider failures**, **1 false refusal** (`Q05`), **1 verification failure** (`Q31`), and **864 ms mean latency**.
- **20-case agent-assisted official PDF audit:** 19 PASS, 0 PARTIAL, 1 FAIL (`Q31`), and 0 citation path errors across 18 checked citations (`pdf_token_cov=1.0000`).
- **Browser & regression verification:** Passed 23/23 agent-assisted live Microsoft Edge checks across all 15 functional areas (zero console/page errors, `390 px` mobile responsive), 122 backend pytest tests, strict TypeScript typecheck, Vite production build, SQLite/corpus/embedding integrity checks, and zero-secret scans.

## 0.4.0 (2026-12-22)

- Added authenticated PDF and HTML document uploads (max 5 MiB, transactional parsing and embedding storage), **Unverified source** labels, searchable integration in the legal library, duplicate rejection (HTTP 409), invalid/unparseable rejection (HTTP 422), and protected attachment downloads.
- Added evidence-ID-only LLM output selection with authoritative SQLite excerpt assembly.
- Added cache-aware cross-platform installation scripts (`install.ps1`, `install.sh`, `scripts/setup_lexai.py`) and shared launcher (`start.ps1`, `start.sh`).
- Added persisted 40-question evaluation runs, Evaluation dashboard, local `scrypt` authentication with expiring hashed Bearer sessions, legacy thread migration, and sanitized usage logging (`GET /usage` + `.usage.log`).
- Passed Day 4 acceptance with 73 backend tests, frontend build, isolated Edge browser integration, corpus integrity checks, and a recorded 40-case live baseline at **28/34 (82.35%) citation accuracy** (6 failed cases: `Q19`, `Q27`, `Q29`, `Q31`, `Q32`, `Q34`; 957 ms mean latency).

## 0.3.0 (2026-12-22)

- Added searchable Legal Library with expandable document/chapter/provision navigation, FTS5 search, authoritative provision reader, and official PDF links.
- Added named research threads with persisted history, refusals, citations, and thread-specific provision pinning.
- Added matter-specific A4 printable research notes (**Print / Save as PDF**) using native browser printing.
- Added the 40-question text-grounded evaluation dataset (`data/evaluation/questions.json`: 34 answerable + 6 refusal cases).
- Verified backward-compatible SQLite migration, 68 backend tests, frontend typecheck/build, and bounded Edge print smoke checks.

## 0.2.0 (2026-12-18)

- Added SQLite FTS5 projections and weighted BM25 keyword retrieval with exact provision-ID precedence and ambiguity handling.
- Added offline CPU `all-MiniLM-L6-v2` ONNX semantic retrieval with an idempotent L2-normalized vector index (`data/processed/semantic.npz`) and corpus compatibility fingerprinting.
- Activated provision-level hybrid retrieval using Reciprocal Rank Fusion (`k=60`) with FTS5 fallback.
- Enforced strict extractive citation validation against authoritative SQLite text and metadata, plus evidence sufficiency checks and separately labeled refusal suggestions.
- Completed integration audit (64 backend tests, 13/14 strict hybrid ranking smoke cases, frontend typecheck/build, live Edge smoke check).

## 0.1.0 (2026-12-17)

- Collected and SHA-256-verified 4 core official PDFs and 15 supporting/historical Gazette and amendment PDFs registered in `data/sources.json`.
- Built deterministic PDF/HTML section parsing with legal provision boundaries, physical page citations, component offsets, and structured schedules (229 provisions, 1,471 chunks).
- Added transactional SQLite corpus ingestion, document/section APIs, and thread/answer/citation schema with foreign-key enforcement.
- Added cited research with bounded retrieval, Gemini primary + NVIDIA fallback provider adapters (plus optional Groq and OpenRouter), literal quote verification, and clickable official provision viewer.
- Built FastAPI foundation, React/Vite/TypeScript frontend, live `/health` status indicator, pinned dependencies, and initial test suite.
