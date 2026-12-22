# Project progress

## Day 1 Phase 1 completed on 2026-12-17

- Reused Python 3.14.3, Node.js 24.11.0, npm 11.6.1, and Git 2.51.0.windows.2 in the supplied empty workspace.
- Created the local Git repository, modular project layout, isolated backend environment, and dependency lockfiles.
- Implemented FastAPI settings, restricted CORS, structured logging, normalized error responses, and SQLite readiness with foreign-key enforcement.
- Built the React landing page and confirmed its loading, unavailable, and connected states in Edge against the live API.
- Recorded setup and architecture decisions, and verified the backend tests, frontend build, and Git exclusions.

## Day 1 Phase 2 completed on 2026-12-17

- Collected and verified four core PDFs and 15 supporting or historical PDFs from official government sources. The 19 originals occupy 19,116,836 bytes locally.
- Registered provenance, byte counts, SHA-256 hashes, page counts, legal versions, and relationships in [data/sources.json](../data/sources.json). The English DPDP Rules are on PDF pages 24–41.
- Recorded the editions, commencement references, draft exclusions, and redistribution conditions in [Corpus sources](CORPUS.md).

## Day 1 Phase 3 completed

- Parsed all four core PDFs into 229 records covering 169 sections, 46 rules, 13 schedules, and one appendix. The records contain 1,242 component references and physical PDF citations.
- Matched the Acts' published arrangements by identifier. Verified that four differences between arrangement headings and substantive headings are present in the source PDFs. The parser uses the substantive headings.
- Verified deterministic output, schedule rows, omitted provisions, English-language page bounds, and safe handling of invalid input. Supporting and historical documents remain in the source registry and raw directory.

## Day 1 Phase 4 completed

- Imported four core documents, 229 provisions, and 1,471 chunks into the local SQLite database. Verified source metadata, complete provision text, component slices, and physical page references.
- Added repository queries, document listing and exact provision endpoints, and the initial thread, answer, and citation tables.
- Repeated import with zero inserts. SQLite integrity and foreign-key checks passed, and the backend and downloader regression suites passed.

## Day 1 Phase 5 completed

- Added statutory keyword retrieval, exact section and rule matching, verified quoted citations, and local refusal when there is insufficient evidence.
- Added the research form, provider errors, refusal state, timing, official PDF links, and clickable full provisions.
- Verified the identity-theft question in Edge with the hosted NVIDIA fallback. The answer cited IT Act section 66C on physical PDF page 26 and persisted with the verbatim excerpt. A separate browser request confirmed the unsupported-question state.
- Phase 5 verified NVIDIA's free hosted Nemotron 3.5 Lightning endpoint while Gemini returned HTTP 401.

## Day 1 milestone v0.1.0 complete on 2026-12-17

- Phase 6 traced the Gemini 401 to a process credential overriding the root `.env`. Gemini 4 Hydrogen is now the verified primary with an explicit root-file credential source. NVIDIA remains the fallback.
- Verified the full research flow in Edge, persisted the answer and literal excerpt, and independently matched the cited PDF page. All regression suites and production builds passed.
- See the [Day 1 report](DAY_1_REPORT.md) for acceptance, known limitations, and the Day 2 plan.

## Day 2 Phase 1 complete

- Preserved the Day 1 lexical retriever and added SQLite FTS5/BM25 indexing for 229 provisions and 1,471 chunks.
- Verified exact ID priority, ambiguity refusal, safe query handling, source citations, idempotent index rebuilds, and corpus/history preservation.
- Compared both retrieval methods with 11 deterministic smoke cases. The lexical baseline passed 9, and FTS5 passed all 11.

## Day 2 Phase 2 complete

- Cached the official MiniLM ONNX model and built 1,471 normalized CPU embeddings in a local NumPy index.
- Verified incremental and repeated builds, model and corpus compatibility, and offline cosine ranking.
- Ran the existing 11 smoke queries plus three paraphrased questions. The semantic top 10 contained the expected provision for 6 of 8 labeled cases, including all three paraphrases.

Next phase is hybrid retrieval. The research API continues using FTS5.

## Day 2 Phase 3 complete

- Activated provision-level hybrid retrieval in the research pipeline using RRF (k=60, up to 20 unique candidates from each ranker). Exact IDs retain priority, document scopes and evidence checks apply, and unavailable semantic search falls back to FTS5.
- Inspected ingestion: each full provision and component is a bounded slice of one provision with validated parent and page bounds. No chunking or cached corpus changes required.
- Hybrid passed all 11 original smoke cases and ranked all three paraphrase targets within four results (two first). The conservative evidence guard refused two paraphrases. Backend: 53 passed.
- Next: broader retrieval and answerability evaluation, including paraphrases and adversarial queries.

## Day 2 Phase 4 complete

- Strict extractive response validation requires each answer passage to match its structured citation and authoritative retrieved text. Provision/chunk ownership and source metadata are independently rechecked in SQLite.
- Existing one-repair behavior, HTTP 502 refusal for persistent invalid responses, clickable citations and persistence are preserved.
- Backend: 57 passed. No live calls, downloads, retrieval or frontend changes.
- Limitation: free-form paraphrases are refused; excerpt relevance and legal contextual completeness require further evaluation.

## Day 2 Phase 5 complete

- Investigated the two refused paraphrases and improved statutory concept coverage using normalized vocabulary and bounded retrieved excerpts. All three existing paraphrases now pass the evidence gate; all 11 original smoke cases still pass.
- Clarified suggested provisions in the UI and verified refusal, clickable source metadata, provider errors and citation separation with regression tests.
- Backend: 64 passed once. Frontend typecheck and build passed. No live provider calls or downloads.

## Day 2 milestone complete on 2026-12-18

- Final integration verified hybrid retrieval, section-local chunks, strict clickable citations, and evidence-based refusal with separately displayed suggestions.
- Hybrid benchmark passed 13/14 strict ranking cases; the safeguards target ranked third. All original cases and paraphrase evidence gates passed.
- Backend 64 passed; downloader 6 passed; frontend typecheck and build passed. SQLite and local index compatibility passed. Live Edge answer and refusal succeeded with a two-attempt provider cap.
- See [Day 2 report](DAY_2_REPORT.md) for results and limitations. Day 3 starts with broader offline evaluation; the final evaluation dataset remains uncreated.

## Day 3 Phase 1 complete on 2026-12-22

- Added an indexed legal library with expandable corpus metadata, FTS5 search, authoritative full provisions and official PDF page links.
- Added named and restorable research threads, persisted history with citations/refusals, and thread-specific provision pins. Existing question-only research requests remain compatible.
- Verified additive SQLite migration against an isolated baseline copy, 66 backend tests, frontend typecheck/build, and one bounded Edge browser smoke. No live model requests or corpus/index reprocessing performed.
- Implementation commit 0e592a8. See [handover](HANDOVER.md) for API, migration, limitations and Phase 2 starting instructions.

## Day 3 Phase 2 complete on 2026-12-22

- Added matter-specific printable research notes with native browser printing, A4 styling, saved citations and refusals, and pinned authoritative provisions.
- Added the 40-case text-grounded dataset at data/evaluation/questions.json with 34 answer cases and 6 refusals.
- Verified 68 backend tests, frontend typecheck/build, bounded Edge print smoke, SQLite integrity and foreign-key enforcement. See DAY_3_REPORT.md and TEST_RESULTS.md.
- Day 3 milestone complete. Day 4 evaluation is deferred.

## Day 4 Phase 1 — 2026-12-22

- Implemented evaluation runner, dashboard, local authentication and scoped research ownership, model settings and sanitized persistent usage logging.
- The baseline live evaluation scored 5/34 citations (14.71%). General evidence-gate and scope changes improved the sole full rerun to 14/34 (41.18%); retrieval 34/34 and correct refusals 6/6 on both. Rerun had four false refusals and 16 verification failures; 80% target remains unmet.
- Final backend regression suite 72 passed, frontend typecheck/build passed, Edge smoke passed, and SQLite integrity and foreign-key enforcement passed. Existing corpus and private research row counts were preserved.
- Phase 1 status PARTIAL. See HANDOVER.md and LOCAL_SETTINGS.md. No Phase 2 work or v0.4.0 tag.

## Citation recovery — evidence selection

The provider now returns only status and stable retrieved chunk IDs. The backend rejects malformed responses, unknown or unretrieved IDs, duplicates, irrelevant selections and refusals containing IDs. It resolves each selected chunk and its verified provision and document in SQLite, checks exact substring and parent offsets, compares authoritative metadata, and constructs the answer from the matching stored excerpts in selection order. Existing API citations, persistence, refusal suggestions and repair behavior are preserved.

Offline verification: from backend, `.venv/Scripts/python.exe -m pytest tests/test_knowledge.py -q` passed 20 tests (3.85 s); `.venv/Scripts/python.exe -m pytest -q` passed 72 tests (10.35 s). No live evaluation was performed. Citation accuracy remains unverified after this change; the last measured result is 14/34. The lexical relevance screen is conservative and cannot independently establish semantic/legal sufficiency; cross-instrument handling and earlier false refusals remain follow-up work.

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
See the Day 4 report for the complete audit and release-safe result.

## Day 5 Phase 1A — legal answer accuracy audit

Completed the agent-assisted [source audit](MANUAL_REVIEW.md) of 20 recorded
cases against four original, hash-verified official PDF editions from baseline
86b9c34 (v0.4.0). Results: 13 PASS, 2 PARTIAL, 4 FAIL, 1 PROVIDER FAILURE.
All 17 recorded citation paths checked; zero path errors. Three answer relevance
issues: Q15 omitted the operative subsection, Q19 added unqualified retention
context, and Q29 mixed intermediary and publisher appeal procedures.
Q27 and Q32 falsely refused; Q31 failed verification; Q34 failed at the provider.
The preserved evaluation and ground truth remain unchanged. No application code
changes or live evaluation. Next authorized implementation should address
subsection selection, citation sufficiency, definition/cross-reference handling,
and failure diagnostics using the source audit.

## Day 5 Phase 1B.3 — diagnostic and offline acceptance

- Added sanitized provider and verification reason codes to the existing
  usage log, with distinct rate-limit, provider failure, invalid evidence
  selection and insufficient evidence outcomes. Existing bounded retry and
  fallback behavior preserved.
- The Q31 and Q34 failure-handling paths were exercised with mocked responses;
  original failure causes remain unknown. Phase 1B.1 and Phase 1B.2 corrections
  remain covered by offline regression tests.
- Backend 122 passed; frontend typecheck and build passed; original SQLite,
  all 19 PDF originals, processed provisions, cached model and semantic index
  verification passed. Six of six benchmark refusal safeguards passed without
  provider calls.
- No live evaluation, application data or index regeneration. The preserved
  40-case evaluation and ground truth remain unchanged.


## Day 5 final release complete — v1.0.0 (2026-12-22)

- Completed agent-assisted live Edge browser testing across all 15 functional areas (23/23 passed, zero console/page errors, 390 px mobile responsive across all views).
- Completed final 40-question live evaluation (`evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json`): **31/34 (91.18%) citation accuracy**, **34/34 (100%) retrieval coverage**, **6/6 (100%) correct refusals**, **0 provider failures**, **1 false refusal** (`Q05`), **1 verification failure** (`Q31`), **864 ms mean latency**.
- Completed fresh 20-case official PDF audit: **19 PASS, 0 PARTIAL, 1 FAIL** (`Q31`), **0 path errors** across 18 checked citations.
- Verified 122 backend tests, frontend typecheck/production build, SQLite/corpus/embedding integrity, and zero secret leaks across 113 tracked files + `frontend/dist` + evaluation artifact.
- Completed `README.md`, `CHANGELOG.md`, `docs/DAY_5_REPORT.md`, `docs/MANUAL_REVIEW.md`, `docs/TEST_RESULTS.md`, `docs/HANDOVER.md`, and `docs/DEMO_HANDOVER.md`.
- Built and verified clean isolated extraction of `release/LexAI-v1.0.0.zip`.
