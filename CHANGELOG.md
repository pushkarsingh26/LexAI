# Changelog

## 1.0.0 (2026-12-22)

- Completed Day 5 testing, evaluation, documentation, and release packaging.
- Prioritized directly responsive statutory subsections, eligibility/exception retention, and separation of distinct legal regimes (`Q15`, `Q19`, `Q29`).
- Resolved statutory definition lookup and cross-instrument reference binding without introducing false positives (`Q27`, `Q32`).
- Added sanitized provider and verification failure reason codes (`reason_code`, `event`, `http_status`) to usage logging, `/usage` API, and evaluation failure rows.
- Completed agent-assisted live Edge browser verification across all 15 functional areas (23/23 checks passed, zero console/page errors, 390 px mobile responsive across all views).
- Completed final 40-question live evaluation (`result-67fb5edc5aec43a9a36263649e76ded4.json`): **31/34 (91.18%) citation accuracy** (up from 82.35% in v0.4.0), **34/34 (100%) retrieval coverage**, **6/6 (100%) correct refusals**, **0 provider failures**, **1 false refusal**, **1 verification failure**, and **864 ms mean latency**.
- Completed fresh 20-case agent-assisted legal source audit against the four hash-verified official PDFs: **19 PASS, 0 PARTIAL, 1 FAIL** (`Q31`), **0 citation path errors**.
- Verified 122 backend tests, frontend typecheck/production build, SQLite/corpus/embedding integrity, zero leaked secrets, and clean isolated extraction of `release/LexAI-v1.0.0.zip`.
- Added `docs/DAY_5_REPORT.md` and `docs/DEMO_HANDOVER.md`.

## 0.4.0 (2026-12-22)

- Completed authenticated PDF/HTML uploads, searchable unverified sources and protected source downloads.
- Added evidence-ID selection, cache-aware installation and shared launcher.
- Passed Day 4 acceptance with 73 backend tests, frontend build, isolated browser integration and corpus integrity.
- Preserved the recorded 40-case evaluation at 82.35% citation accuracy; six failed cases remain.

## Day 4 Phase 1 (2026-12-22)

- Added persisted evaluation runs, per-case results, and independent retrieval and citation metrics.
- Added local authentication, expiring sessions and isolated research ownership with legacy migration.
- Added authenticated provider usage, sanitized usage logging and operator settings documentation.

## 0.3.0 (2026-12-22)

- Added matter-specific A4 printable research notes with native browser printing, saved citations and refusals, and pinned authoritative text.
- Added 40 text-grounded evaluation cases covering four indexed legal documents and out-of-scope refusals.
- Verified 68 backend tests, frontend typecheck/build, bounded Edge print smoke and SQLite integrity.

## Day 3 Phase 1 (2026-12-22)

- Added a searchable legal library with expandable chapter and provision navigation and official PDF references.
- Added named research threads with restored verified history, refusals and thread-specific pins.
- Verified backward-compatible SQLite migration, 66 backend tests, frontend build and bounded Edge smoke.

## 0.2.0 (2026-12-18)

- Added SQLite FTS5 projections and BM25 keyword retrieval with exact provision matching, ambiguity handling, and a reproducible lexical comparison.
- Added offline CPU MiniLM semantic retrieval with an idempotent normalized vector index and corpus compatibility checks.
- Activated provision-level hybrid retrieval and exact identifier precedence.
- Enforced strict extractive citation validation against authoritative provision text and metadata.
- Improved evidence sufficiency and added separately displayed verified refusal suggestions.
- Completed the bounded integration audit and documented remaining ranking and evaluation limitations.

## 0.1.0 (2026-12-17)

- Collected and verified four core legal documents and 15 related Gazette, amendment, and historical sources.
- Added a checksum-pinned corpus registry, a repeatable downloader, and verification tests.
- Added deterministic PDF and HTML parsing with legal provision boundaries, physical citations, structured schedules, and corpus validation.
- Added transactional SQLite corpus ingestion, exact provision lookups, and document and citation models.
- Added cited research with bounded statutory retrieval, provider fallback, exact quote verification, and a research form that opens the original provisions.
- Verified Gemini 4 Hydrogen against the live legal corpus and retained the verified NVIDIA fallback. Added explicit Gemini credential-source selection and suppressed repeated authentication failures within a backend process.
- Added the FastAPI foundation with SQLite readiness, foreign-key enforcement, structured logs, and restricted development CORS.
- Added the React landing page with live health checks and loading, unavailable, and connected states.
- Added pinned dependencies, five passing backend test cases, Windows setup instructions, and phase handoff documentation.
