# Day 5 final report — LexAI v1.0.0

**Date:** 2026-12-22
**Status:** PASS (release acceptance criteria met; citation accuracy 91.18% vs. 80% target)
**Baseline:** `4e0832d` (docs head `f2bbdba`, prior tag `v0.4.0` at `86b9c34`)

## Summary

Day 5 completed all authorized evidence-selection improvements, failure diagnostics, agent-assisted live browser verification against real configured LLM providers, the final 40-question live evaluation, the 20-case official-PDF legal audit, final documentation, clean release packaging, and the demonstration handover.

## Phase 1 — Live browser testing (agent-assisted)

Executed via headless Microsoft Edge CDP against the real launcher (`scripts/setup_lexai.py launch`), an isolated SQLite copy of the production database (preserving all 6 original threads, 6 answers, 3 citations, and 0 production user accounts), and the real live `.env` LLM providers (Gemini primary + NVIDIA fallback).

- **Result:** **23/23 checks passed**, **0 console errors**, **0 page errors**.
- **Live provider path verified:** Gemini returned HTTP 429 (`rate_limited`); bounded fallback switched to `nvidia/nemotron-3.5-lightning-30b-a3b`, answering IT Act identity theft in 653 ms provider time (1,624 ms end-to-end wall time, 2,371 tokens) with exact Section 66C excerpt and clickable PDF link (`#page=26`). Unsupported Canadian tax question refused locally in 45 ms (`retrieval_insufficient`) with no provider call.
- **Verified areas:** invalid login error state, valid login, thread creation & persistence across reload, live cited research, clickable official PDF links, local refusal & separated suggestions, pin/unpin provisions, A4 printable research note (53,221-byte PDF via CDP), library navigation (4 docs, chapters, provisions), FTS5 keyword search (`66C`), PDF & HTML uploads (2 PDF + 1 HTML provisions, unverified labels, authenticated download), duplicate (HTTP 409), invalid extension (client), and unparseable HTML (HTTP 422) rejections, evaluation dashboard (3 saved runs, 40 rows), usage & status view, 390 px mobile responsiveness (`scrollWidth == 390` on Research, Evaluation, Usage, Library), and logout with session token cleared.
- **Isolated DB integrity post-test:** `integrity_check=ok`, `foreign_key_check=[]`, 6 documents, 232 sections, 1,476 chunks, 2 uploaded sources, 5 uploaded embeddings, 7 threads, 8 answers, 4 citations, 1 user.
- **Minor observations (non-defects):** `favicon.ico` returns HTTP 404 (cosmetic browser default); fine-grained `reason_code`, `event`, and `http_status` are exposed in `GET /usage` JSON and `data/lexai.usage.log` while the `Usage and status` UI table displays Timestamp, Provider, Model, Status, Latency, and Tokens.
- **Documentation note:** This testing was **agent-assisted automated browser testing**, not human manual testing.

## Phase 2 — Final 40-question live evaluation

Executed `backend/evaluate_local.py` against the unchanged ground-truth dataset (`data/evaluation/questions.json`, SHA-256 `070a22cbff078a07a7d358507d4fa76484bd6f206b512010d1df563c89963d97`) and live configured providers. Runtime: **35.8 s**.

- **Final artifact:** `evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json` (also in `data/evaluation/`), SHA-256 `6d1f30031ff9c60a5c8ed1358291bb654e73796cf1a1ea22e7660a420701ab66`.
- **Preserved historical artifact:** `evaluation/result-c3f051c0da374c589aa40812a336b693.json`, SHA-256 `e725e6fceebf0670b3e5716534c5f17b38001859de2ff9796a3d3ec3b3057b4b` (byte-identical, untouched).

### Comparison with historical benchmark

| Metric | Day 4 v0.4.0 (`result-c3f051c0...`) | Day 5 v1.0.0 (`result-67fb5edc...`) | Change |
| --- | ---: | ---: | ---: |
| Completed cases | 40/40 | 40/40 | — |
| Citation accuracy (34 answer cases) | 28/34 (82.35%) | **31/34 (91.18%)** | **+8.82 pp (+3)** |
| Retrieval coverage (34 answer cases) | 34/34 (100.0%) | **34/34 (100.0%)** | 0 |
| Correct refusal rate (6 refusal cases) | 6/6 (100.0%) | **6/6 (100.0%)** | 0 |
| Overall refusal rate | 8/40 (20.0%) | 7/40 (17.5%) | -2.5 pp |
| False refusals | 2 | **1** (`Q05`) | -1 |
| Verification failures | 1 | 1 (`Q31`) | 0 (now diagnosed) |
| Terminal provider failures | 1 | **0** | **-1** |
| Mean latency | 957 ms | **864 ms** | **-93 ms** |

**Why results improved:**
- Phase 1B.1 scoped subsection/relevance ranking fixed `Q15` (now selects exact operative `6(4)`), `Q19` (now cites `section:12` without unqualified `8(7)`), and `Q29` (now selects exact `rule:3A(6)` without publisher Rules 10/12/14).
- Phase 1B.2 definition and cross-reference handling fixed `Q27` (now selects exact `rule:10(2)(a)`) and `Q32` (now cites exact `rule:7` without false refusal).
- Bounded HTTP 429 cooldown (Gemini returned HTTP 429 twice) + NVIDIA fallback eliminated the terminal provider failure (`Q34` answered accurately from `rule:17`).
- Phase 1B.3 sanitized diagnostics captured the exact reason code for the single remaining verification failure (`Q31`: `irrelevant_or_insufficient_selection`).

**Remaining non-correct cases (3/34):**
- `Q05` (`unsupported`, false refusal by `nvidia`): IT Act s. 9 was retrieved first, but the provider refused to answer.
- `Q22` (`answered`, extra citation): exact `dpdp-act-2023:section:15` was cited alongside supplemental `dpdp-act-2023:section:28` (Board procedure).
- `Q31` (`verification_failure`, `reason_code: irrelevant_or_insufficient_selection`, `nvidia`): Rule 6 was retrieved alongside Rule 4; the provider's evidence selection failed relevance validation.

## 20-case fresh live legal source audit (agent-assisted)

Audited the same 20 cases from Day 5 Phase 1A (`Q01, Q07, Q09, Q13, Q15, Q17, Q19, Q23, Q24, Q25, Q27, Q29, Q30, Q31, Q32, Q33, Q34, Q35, Q37, Q40`) against the four hash-verified official PDFs using PyMuPDF:

- **Day 5 Phase 1A (historical v0.4.0):** 13 PASS, 2 PARTIAL, 4 FAIL, 1 PROVIDER FAILURE (0 path errors across 17 citations).
- **Day 5 final (live v1.0.0):** **19 PASS, 0 PARTIAL, 1 FAIL** (`Q31`), **0 path errors** across all 18 verified citations (16 in the 20-case set + 2 in `Q22`), each with `pdf_token_cov=1.0000`, `missing=[]`, exact URL, SHA-256, and valid physical page bounds.

See [docs/MANUAL_REVIEW.md](MANUAL_REVIEW.md) for full details.

## Phase 4 — Final verification & security audit

- **Backend tests:** `122 passed in 13.33 s`.
- **Frontend:** `tsc --noEmit` and `vite build` passed (`Vite 8.4.4`, `131 ms`).
- **SQLite (`data/lexai.sqlite3`):** `integrity_check=ok`, `foreign_keys=1`, `0` violations, 4 docs, 229 sections, 1,471 chunks, matching FTS counts, 6 original threads, 6 answers, 3 citations, 0 users.
- **Corpus & embeddings:** 19/19 original PDFs verified (SHA-256, byte size, page count); 229 provisions; semantic index `(1471, 384)` normalized float32 with matching fingerprint `99c395c23392e08e5fa0e8dfb07aad543904ea6aabbc00a73cbb5c6d7ad66187`; `model.onnx` and `tokenizer.json` SHA-256 match `manifest.json`.
- **Secret audit:** 113 tracked files + `frontend/dist` + final evaluation JSON scanned for 6 credential patterns and all 4 real `.env` API key values — **0 hits**.
- **Release packaging (`release/LexAI-v1.0.0.zip`):** Verification results (size, SHA-256, clean extraction install time, and startup check) are appended to [docs/TEST_RESULTS.md](TEST_RESULTS.md) and [docs/HANDOVER.md](HANDOVER.md) after archive creation to avoid self-referential hashes inside the archive.

## Release archive verification

- **Path:** `release/LexAI-v1.0.0.zip` (119 files, 2,666,552 bytes / 2.54 MiB)
- **SHA-256:** `eeb6b857623346ee167c1f2c8f7ff68d67b298ccbaf482e33f9cc54d69aef55b`
- **Clean-extraction install time:** **75.2 s** (75.7 s external wall time; warm pip/npm caches, fresh venv, `npm ci`, SQLite ingest, MiniLM download/verify, 1,471 vectors reused in 0.547 s)
- **Startup & API check:** frontend HTTP 200, `POST /auth/login` 200, `/health` 200, `/documents` 200 (4), `/sections/it-act-2000:section:66C` 200, `/search?q=66C` 200 (1), semantic index `(1471, 384)` valid.
- **Note:** `release/LexAI-v1.0.0.zip` was built prior to appending these post-build archive metrics (SHA-256 and size) to avoid self-referential hashes inside the archive.
