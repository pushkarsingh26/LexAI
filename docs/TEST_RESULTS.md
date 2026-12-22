# Phase 1 verification

Executed on 2026-12-17 in PowerShell on Windows. Runtime versions were Python 3.14.3, SQLite 3.50.4, Node.js 24.11.0, npm 11.6.1, and Git 2.51.0.windows.2.

| Command or check | Observed result |
| --- | --- |
| `python -m venv backend/.venv` | Created an isolated environment. |
| `backend/.venv/Scripts/python.exe -m pip --timeout 15 --retries 1 install -q -r backend/requirements.txt` and `backend/.venv/Scripts/python.exe -m pip check` | Installed the pinned set. No broken requirements found. |
| From `backend`, `.venv/Scripts/python.exe -c 'from app.main import app; import sqlite3; print(app.title, sqlite3.sqlite_version)'` | Printed `LexAI 3.50.4`. |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q` | **5 passed**. Covered health, SQLite foreign keys, allowed and rejected origins, the 404 envelope, and a database failure returning 503. |
| From `frontend`, `npm ci --fetch-retries=1 --fetch-timeout=15000` | Clean install from the lockfile. |
| From `frontend`, `npm run typecheck` and `npm run build` | TypeScript passed. Vite emitted HTML, CSS, and JavaScript into `dist`. |
| `node $env:TEMP/lexai-phase1-smoke.mjs` | One-off Edge DevTools check served the production build through Vite preview on port 5173. Edge displayed **Checking connection** with the request paused, then **Backend unavailable** after resuming with the backend stopped. |
| Same smoke check, using `backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000` | Uvicorn completed startup after verifying SQLite. Live `GET /health` returned HTTP 200, `{"status":"ok","database":"ok"}`, and the expected loopback CORS header. Using **Check again** in Edge displayed **Backend connected**. |
| `git check-ignore -v .env .env.local frontend/.env.production private.key backend/.venv/pyvenv.cfg data/lexai.sqlite3 data/raw/example.pdf frontend/dist/index.html` | All paths were ignored. A separate `git check-ignore .env.example` returned 1, confirming the example could be tracked. |
| `git status --short` and `git remote -v` | Reviewed project files for the local commit. No remote was configured. |

The initial Python download hit a connection reset and succeeded on retry. The first npm lockfile missed two transitive packages. Regenerating it in a clean directory and rerunning `npm ci` resolved the issue.

To repeat the browser check manually, start the frontend using the README, open it with the backend stopped, then start the backend and select **Check again**.

## Phase 2 verification on 2026-12-17

| Command or check | Observed result |
| --- | --- |
| `git log -1 --oneline`, `git status --short --branch` and backend `python -m pytest -q` | Confirmed the clean Phase 1 foundation at `98156b5`. Five backend tests passed. |
| `backend/.venv/Scripts/python.exe scripts/download_corpus.py` | Downloaded all 19 official PDFs after correcting one identity marker and registering the IT Rules corrigendum. |
| Repeated `backend/.venv/Scripts/python.exe scripts/download_corpus.py` | All 19 were verified in place. The registry hash was unchanged and the raw directory still contained 19 PDFs. |
| `backend/.venv/Scripts/python.exe scripts/download_corpus.py --check` | All 19 local PDFs matched their recorded SHA-256 hashes, byte lengths, identity samples, and page counts. |
| `Get-FileHash -Algorithm SHA256` and `pdfinfo` for each registry path | Independently matched all 19 hashes and page counts. Total size 19,116,836 bytes. |
| `pdftoppm` on the four core title or opening pages | Visually confirmed the titles and edition labels. Poppler reported font fallbacks on the India Code covers, whose title text remained legible. |
| `backend/.venv/Scripts/python.exe -m pytest -q scripts/test_download_corpus.py` | Six passed. HTML and misleading PDF content types were rejected, existing bytes were preserved, unofficial redirects were stopped, and transient errors were limited to two retries. |
| `backend/.venv/Scripts/python.exe -m pip check` | No broken requirements. PDF validation used pypdf 7.4.0. |
| `git check-ignore data/raw/it-act-2000.pdf` | Raw copies stay out of Git. |

## Phase 3 verification on 2026-12-17

| Command or check | Observed result |
| --- | --- |
| `backend/.venv/Scripts/python.exe scripts/parse_corpus.py` | Parsed four core PDFs into 229 top-level records and 1,242 component references. Zero duplicate, missing, unexpected, malformed, or invalid-page records. Four source-heading differences were reported. |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q` | 23 passed, including 18 parser cases. The official-PDF fixture ran the CLI twice in an isolated output directory and matched the hashes of all three output files. |
| `backend/.venv/Scripts/python.exe -m pytest -q scripts/test_download_corpus.py` | Six downloader regression cases passed. |
| Independent PyMuPDF text and coordinate check | Matched the actual arrangement and body headings for IT Act sections 16, 64, and 82 and DPDP Act section 41 on physical body pages 14, 25, 33, and 22 respectively. |
| Official-PDF citation and text tests | Checked IT Act sections 66C, 70B, and 87, DPDP Act sections 6 and 21, DPDP Rules 10 and 23, and IT Rules 3 and 3A at their physical PDF coordinates. Also checked IT Act section 66A's omission notice and schedules in three source files. |
| `backend/.venv/Scripts/python.exe -m pip check` and `git diff --exit-code -- data/sources.json` | Dependencies consistent. The 19-entry source registry was unchanged. |

## Phase 4 verification on 2026-12-17

| Command or check | Observed result |
| --- | --- |
| `backend/.venv/Scripts/python.exe scripts/ingest_corpus.py` | Inserted four documents, 229 provisions, and 1,471 chunks in `data/lexai.sqlite3`. |
| Repeated `backend/.venv/Scripts/python.exe scripts/ingest_corpus.py` | Zero inserts. Counts remained four documents, 229 provisions, and 1,471 chunks. |
| Python `sqlite3` verification | `PRAGMA integrity_check` returned `ok`. `PRAGMA foreign_key_check` returned zero rows. No duplicate IDs. All document metadata, provision text and provenance, and chunk text matched the input. Database size was 3,403,776 bytes. |
| Live Uvicorn HTTP smoke check on loopback | `GET /documents` returned four matching sources. Exact section retrieval returned HTTP 200 with matching text, source, and pages for IT Act 66C, DPDP Act 6, DPDP Rule 10, and IT Rule 3A. Malformed IDs returned 422 and unknown provisions returned 404. |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q` | 27 passed, including ingestion, idempotency, transaction rollback, citation relationship, and exact lookup tests. |
| `backend/.venv/Scripts/python.exe -m pytest -q scripts/test_download_corpus.py` | Six passed. |

## Phase 5 verification on 2026-12-17

| Command or check | Observed result |
| --- | --- |
| Gemini model metadata GET and live generation attempts | Gemini returned HTTP 401. The metadata probe reported `UNAUTHENTICATED` and `ACCESS_TOKEN_TYPE_UNSUPPORTED`. The configured key was preserved. |
| OpenRouter free routes | The key metadata reported a free-tier account. Attempts returned rate limiting or a response without answer text. This provider is available as an adapter and is inactive in the local fallback configuration. |
| Edge production-preview smoke test against live Uvicorn | Submitted “What is identity theft under the Information Technology Act, 2000?” with NVIDIA selected for the isolated smoke process. NVIDIA `nvidia/nemotron-3.5-lightning-30b-a3b` returned a verified answer in **2,996 ms**, citing IT Act section 66C, physical PDF page 26. The answer described fraudulent or dishonest use of another person's electronic signature, password, or other unique identification feature and the statutory maximum penalties. Clicking the citation opened the stored provision. Verified no horizontal overflow at 390 px. |
| SQLite and PDF digest check | Live answer ID 3 and its Section 66C citation and verbatim excerpt were present. The excerpt matched the stored chunk, the cited SHA-256 matched the original PDF, and SQLite integrity and foreign-key checks passed. |
| Unsupported browser query | “What is the deadline for filing a Canadian personal income tax return?” showed **Insufficient evidence**. Retrieval refused locally without spending a provider request. |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q` | 33 passed. Covered fallback routing, fabricated citations, altered excerpts, missing citations, one repair, provider failure, blank input, and persistence. |
| From the root, `backend/.venv/Scripts/python.exe -m pytest -q scripts/test_download_corpus.py` and `npm --prefix frontend run build` | Six downloader tests passed. Frontend type check and production build passed. |
| `git check-ignore .env` | The configured credentials file remains ignored. |

## Phase 6 final audit on 2026-12-17

| Command or check | Observed result |
| --- | --- |
| Two official Gemini `GET /v1beta/models/gemini-4-hydrogen` probes with `x-goog-api-key` | The inherited process credential took precedence and returned 401 with `UNAUTHENTICATED` and `ACCESS_TOKEN_TYPE_UNSUPPORTED`. The differing root-file credential returned 200 and advertised `generateContent`. No credential values changed. |
| Live Edge smoke test against Vite preview and Uvicorn | With normal local startup settings, Gemini `gemini-4-hydrogen` answered the identity-theft question in **7,350 ms**. The UI opened the cited Section 66C provision and had no horizontal overflow at 390 px. The NVIDIA fallback was previously verified on the same question in 2,996 ms. |
| SQLite answer and independent raw PDF check | Answer ID 4 was stored with its Section 66C citation and exact excerpt. The quoted text matched both stored chunk text and the raw PDF on physical page 26. The PDF's SHA-256 matched the citation. |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q` | **35 passed**, including credential precedence, authentication suppression, evidence refusal and validation, persistence, parsing, ingestion, and lookup. |
| `backend/.venv/Scripts/python.exe -m pytest -q scripts/test_download_corpus.py` | **6 passed**. |
| `npm --prefix frontend run typecheck` and `npm --prefix frontend run build` | Both passed. |
| Corpus SHA-256 audit and SQLite PRAGMAs | All 19 local PDFs matched the registry. Four core documents, 229 provisions, and 1,471 chunks matched their inputs. `integrity_check` returned `ok` and `foreign_key_check` returned zero rows. |
| Git ignore, tracked source, and browser bundle checks | Root `.env` ignored, with no tracked history in the repository refs. Checked tracked files for credential patterns and the production JavaScript for the actual configured key values. No matches. |

## Day 2 Phase 1 — baseline and keyword retrieval

SQLite 3.50.4 supports FTS5 on the existing Python 3.14.3 environment.

| Command or check | Observed result |
| --- | --- |
| `backend/.venv/Scripts/python.exe scripts/benchmark_retrieval.py --method lexical --runs 5` | Day 1 baseline passed 9/11 cases. Median 8.162 ms, p95 31.679 ms. |
| `backend/.venv/Scripts/python.exe scripts/benchmark_retrieval.py --method fts5 --runs 5` | FTS5 passed 11/11 cases. Median 2.177 ms, p95 9.271 ms. |
| `backend/.venv/Scripts/python.exe scripts/index_fts.py` (twice) | Both rebuilds returned 229 section and 1,471 chunk entries. |
| `backend/.venv/Scripts/python.exe scripts/ingest_corpus.py` | Repeated import inserted zero documents, provisions, and chunks. |
| Independent SQLite checks | Both FTS integrity checks passed. Counts matched distinct IDs. Indexed text matched authoritative text. `PRAGMA integrity_check` returned `ok`; `foreign_key_check` returned zero rows. |
| Authoritative table snapshot hashes | All six base tables were unchanged. Four documents, 229 provisions, 1,471 chunks, four threads, four answers and two citations were preserved. |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q` | 49 passed, including 14 added FTS5 smoke and regression cases. |
| `backend/.venv/Scripts/python.exe -m pytest -q scripts/test_download_corpus.py` | Six passed. |

The benchmark uses five measured queries per case after one warm-up, fresh SQLAlchemy sessions, a four-provision limit and 3,200 characters per provision. Timing includes database lookup and evidence selection, excluding model generation. Baseline failures were ambiguous Section 2 and Rule 3 lookups. FTS5 returned both candidates and refused to assert sufficient evidence. These 11 smoke cases are a preliminary check, with broader evaluation deferred.

## Day 2 Phase 2 — CPU semantic retrieval

| Command or check | Observed result |
| --- | --- |
| `backend/.venv/Scripts/python.exe scripts/semantic_index.py download` | Verified the pinned ONNX and tokenizer files. Cached artifacts total 90,871,461 bytes. The model files were downloaded once. |
| `backend/.venv/Scripts/python.exe scripts/semantic_index.py build` | Encoded 1,471 chunks in 61.085 seconds on CPU. The index occupies 3,294,008 bytes. |
| Repeated `scripts/semantic_index.py build` | Reused all 1,471 vectors with zero new embeddings in 0.094 seconds. |
| `backend/.venv/Scripts/python.exe scripts/semantic_index.py benchmark --top-k 10` | 14 queries, 8 labeled expected provisions, 6 top-10 hits. All three paraphrases hit. Median 20.48 ms, p95 27.84 ms. |
| Independent NumPy and SQLite checks | Verified float32 matrix shape 1,471 × 384, unit norms, matching chunk and section IDs, SQLite integrity and foreign keys. |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q`; `pip check` | 51 passed. Dependency check reported no broken requirements. |

Timing used one warm-up and one measured search per query. The two exact identifier cases (Section 66C and DPDP Rule 10) missed in semantic-only ranking. The irrelevant and ambiguous cases can still receive nearest-neighbor candidates; this ranking is not an answerability decision. FTS5 remains the active research retriever. The initial tokenizer 1.0.0 lacked the expected encoding API; the compatible 0.22.2 pin resolved the issue without downloading the model again. [Official ONNX export](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/main/onnx/model.onnx)

## Day 2 Phase 3 — hybrid retrieval

| Command or check | Observed result |
| --- | --- |
| `backend/.venv/Scripts/python.exe scripts/benchmark_retrieval.py --method fts5 --runs 1` | 11/11 passed; median 1.952 ms, p95 4.443 ms. |
| `backend/.venv/Scripts/python.exe scripts/benchmark_retrieval.py --method hybrid --runs 1` | 13/14 passed with strict top-1 criteria; all 11 original cases passed. Median 13.460 ms, p95 30.045 ms across 14 queries. All three paraphrase targets ranked 1, 3, and 1 respectively. Two paraphrases were refused by the existing evidence guard. |
| From backend, `.venv/Scripts/python.exe -m pytest -q` | 53 passed in 7.61 seconds, including RRF deduplication, exact priority and semantic fallback. Full suite run once. |
| Ingestion inspection | Full chunks and components are validated provision-local slices; unchanged. Existing 1,471 embeddings reused. |

No live provider calls or model downloads. One warm-up and one measured retrieval per benchmark case.

## Day 2 Phase 4 — strict citation validation

| Command or check | Observed result |
| --- | --- |
| From backend, `.venv/Scripts/python.exe -m pytest -q` | 57 passed in 7.97 seconds. One full run. Mocked provider regression cases exercise existing but unretrieved IDs, altered excerpts, unsupported prose, exact quotation repairs, persistence and citation metadata. |
| `backend/.venv/Scripts/python.exe --version` | Python 3.14.3. |

No live LLM calls or downloads. Extractive validation establishes passage provenance and literal support, but contextual relevance is a remaining limitation.

## Day 2 Phase 5 — refusal and evidence sufficiency

| Command or check | Observed result |
| --- | --- |
| `backend/.venv/Scripts/python.exe --version`; `node --version` | Python 3.14.3, Node v24.11.0. |
| `backend/.venv/Scripts/python.exe scripts/benchmark_retrieval.py --method hybrid --runs 1` | Baseline 13/14 ranking cases, identity and consent refused. After changes 13/14 ranking cases, all three paraphrases supported, all 11 original cases passed. The safeguards target remains third. |
| From backend, `.venv/Scripts/python.exe -m pytest -q` | 64 passed in 8.48 seconds, one full run. Includes ambiguous and unsupported questions, paraphrases, provider refusal and clickable verified suggestions. |
| `npm --prefix frontend run build` | TypeScript typecheck and Vite production build passed. |

No live model requests, model downloads or dependency changes. No browser smoke was performed for the UI wording-only change.

## Day 2 Phase 6 — final integration audit (2026-12-18)

| Command or check | Observed result |
| --- | --- |
| From root, backend/.venv/Scripts/python.exe scripts/benchmark_retrieval.py --method hybrid --runs 1 | 13/14 strict ranking cases; 11/11 original cases; all three paraphrases supported. Median 17.448 ms, p95 39.084 ms. Safeguards expected rule ranked third. |
| From backend, .venv/Scripts/python.exe -m pytest -q | 64 passed in 8.84 s, one full run. |
| From root, backend/.venv/Scripts/python.exe -m pytest -q scripts/test_download_corpus.py | 6 passed in 0.28 s, one full run. |
| npm --prefix frontend run build | Typecheck and Vite build passed. |
| Inline Python SQLAlchemy and sqlite3 audit (PRAGMAs, counts, substring and FTS body comparisons, semantic load_index and fingerprint) | Integrity ok; zero foreign-key violations; enforcement 1; 229 sections, 1,471 chunks and matching FTS rows; zero slice or FTS body mismatches; semantic fingerprint and normalized float32 (1471, 384) cache valid. |
| node $env:TEMP/lexai-day2-smoke.mjs | Initial script syntax error before server or network activity. Corrected and ran once with Vite preview, Uvicorn and headless Edge; connected; answer in 4.56 s; Section 66C opened; official URL #page=26. Refusal in 0.47 s with four separate suggestions and no blockquotes. |
| Inline SQLite citation join audit | Answer 5: one citation to Section 66C, PDF page 26, exact excerpt present in both section and chunk. Answer 6: zero citations. |

Python 3.14.3, Node 24.11.0, npm 11.6.1. The temporary audit launcher capped TextModel._request at two attempts. Configured providers Gemini and NVIDIA were retained. Server stdout was suppressed by the browser launcher, so exact provider and actual request count were not captured. The unsupported benchmark and service branch establish local refusal without generation. No model downloads, re-embedding or dependency changes. No repeated full test runs.

## Day 3 Phase 1 verification (2026-12-22)

| Command or check | Observed result |
| --- | --- |
| From backend, .venv/Scripts/python.exe -m pytest -q | 66 passed in 14.83 s, one full run. Added library search/list/lookup and thread creation/history/isolation/pin/invalid-ID regressions. |
| From frontend, npm run build | Typecheck (tsc --noEmit) passed once and Vite 8.4.4 production build passed once (219 ms). |
| node --check $env:TEMP/lexai-day3-smoke.mjs | Syntax check passed. |
| node $env:TEMP/lexai-day3-smoke.mjs | One bounded Edge CDP smoke against Vite preview and FastAPI: four documents, expanded chapter/provision navigation, exact 66C search, physical PDF page 26, pin, second-thread isolation, switch, reload, unpin and existing saved history passed. Backend ran on a temporary SQLite backup with TextModel.generate blocked. |
| Inline sqlite3 comparison of data/lexai.sqlite3 and temporary backup | Original and migrated counts: documents 4, sections 229, chunks 1471, section_fts 229, chunk_fts 1471, answers 6, citations 3. Original answer records identical. New answers.details column and provision_pins table present. Integrity ok; foreign_key_check empty. Foreign-key enforcement covered by existing backend tests. |
| git diff --cached --check | Passed before implementation commit 0e592a8. |

Python 3.14.3, Node 24.11.0, npm 11.6.1. Existing environment reused. No live LLM requests, dependency installation, corpus reprocessing or re-embedding. Smoke mutations were confined to the temporary backup. Startup retains the existing FTS projection refresh behavior.

## Day 3 Phase 2 verification (2026-12-22)

| Command or check | Observed result |
| --- | --- |
| From backend, .venv/Scripts/python.exe -m pytest -q | 68 passed in 10.36 s, one full run. Includes print-source completeness, citation/pin preservation, empty matter isolation, and evaluation structure and authoritative evidence checks. |
| From frontend, npm run build | Typecheck (tsc --noEmit) passed once; Vite 8.4.4 production build passed once (174 ms). |
| node --check $env:TEMP/lexai-day3-phase2-smoke.mjs; node $env:TEMP/lexai-day3-phase2-smoke.mjs | Syntax check and one bounded Edge CDP smoke passed. Vite production preview and FastAPI used an isolated SQLite backup and blocked TextModel generation. Verified saved questions/answers, exact cited excerpts, full pinned provision, official PDF page link, print invocation, print-only visibility, PDF generation and isolated empty matter. |
| Inline Python SQLite dataset validation | 40 unique cases, 34 canonical answer identifiers and exact rationale excerpts matched authoritative text; six refusals have no expected citations. |
| backend/.venv/Scripts/python.exe -m pytest -q backend/tests/test_evaluation_dataset.py | Targeted dataset test passed after rationale refinement. Two intermediate refinement scripts failed assertions due to mismatched case IDs/text; no writes occurred on those attempts. Final refinement keyed by canonical identifiers passed. |
| Read-only SQLite PRAGMAs and counts | integrity_check ok; foreign_key_check empty; foreign_keys 1. Documents 4, sections 229, chunks 1471, threads 6, answers 6, citations 3. Original database preserved. |

No live LLM calls or network corpus requests. Existing dependencies and indexes reused. Browser print invocation was intercepted to verify the native call and CDP generated the PDF without an interactive print dialog.

## Day 4 Phase 1 verification (2026-12-22)

| Command or check | Observed result |
| --- | --- |
| From backend, .venv/Scripts/python.exe evaluate_local.py (baseline, one run) | 40/40 complete; 5/34 citation accuracy; 34/34 retrieval; 35 refusals, 6/6 correct, 29 false; zero terminal provider failures or verification failures; mean 1,436 ms. Gemini HTTP 503 once. |
| Offline gate check against all 40 bundled questions | Revised gate opens 33/34 answerable cases, refuses all six refusal cases; Q32 remains unsupported. |
| From backend, .venv/Scripts/python.exe evaluate_local.py (one full rerun) | 40/40 complete; 14/34 citations (41.18%); 34/34 retrieval; 10 refusals, 6/6 correct, 4 false; 16 verification failures; 0 terminal provider failures; mean 9,327 ms. Gemini 7 HTTP 503, 7 HTTP 429 and 2 unusable-response warnings. |
| From backend, .venv/Scripts/python.exe -m pytest -q (initial regression run) | 68 passed, 2 failed in 11.68 s. Scoped gate admitted a wrong canonical-ID topic and unsupported location qualifier. Corrected and targeted tests passed. |
| From backend, .venv/Scripts/python.exe -m pytest -q tests/test_fts.py | 20 passed in 2.00 s. |
| From backend, .venv/Scripts/python.exe -m pytest -q tests/test_phase4.py tests/test_knowledge.py tests/test_fts.py | 43 passed in 5.02 s. |
| From backend, .venv/Scripts/python.exe -m pytest -q (final after corrections and new tests) | 72 passed in 11.00 s. |
| npm --prefix frontend run typecheck; npm --prefix frontend run build | Passed; build's existing script also invokes typechecking. Vite production build 217 ms. |
| node $env:TEMP/lexai-day4-smoke.mjs | One bounded headless Edge smoke passed login, research workspace, saved evaluation results, independent retrieval/citation metrics, usage view and logout. FastAPI used SQLite backup and live provider generation blocked. |
| Actual SQLite schema migration and PRAGMAs | Before/after 4 documents, 229 sections, 1,471 chunks, 6 threads, 6 answers, 3 citations. Integrity ok; foreign_key_check empty; foreign_keys 1. |
| git diff --check | Passed, with Windows line-ending notices only. |

No corpus downloads, re-embedding, dependency installs, or third live evaluation. Both result JSON files remain in data/evaluation and are Git-ignored. New persistent usage logging and rate-limit cooldown were implemented while the rerun was already executing; the rerun used the earlier provider client. Final gate corrections were confirmed offline on all 40 cases. Raw invalid generation output was not retained. The 80% generated-answer accuracy target was not met.

## Citation recovery — evidence selection

The provider now returns only status and stable retrieved chunk IDs. The backend rejects malformed responses, unknown or unretrieved IDs, duplicates, irrelevant selections and refusals containing IDs. It resolves each selected chunk and its verified provision and document in SQLite, checks exact substring and parent offsets, compares authoritative metadata, and constructs the answer from the matching stored excerpts in selection order. Existing API citations, persistence, refusal suggestions and repair behavior are preserved.

Offline verification: from backend, `.venv/Scripts/python.exe -m pytest tests/test_knowledge.py -q` passed 20 tests (3.85 s); `.venv/Scripts/python.exe -m pytest -q` passed 72 tests (10.35 s). No live evaluation was performed. Citation accuracy remains unverified after this change; the last measured result is 14/34. The lexical relevance screen is conservative and cannot independently establish semantic/legal sufficiency; cross-instrument handling and earlier false refusals remain follow-up work.

## Day 4 Phase 2 — installer verification

| Command or check | Actual result |
| --- | --- |
| python -m py_compile scripts/setup_lexai.py | Passed. |
| PowerShell Parser.ParseFile for install.ps1 and start.ps1 | Passed. |
| Git Bash bash -n install.sh and start.sh | Passed; Linux/macOS runtime untested. |
| Isolated Windows checkout: install.ps1 -Cache <original checkout> | Exit 0; 66.5 s installer time; warm package caches, fresh dependencies and SQLite; 4 documents, 229 sections, 1471 chunks; 1471 vectors reused, zero new. |
| Repeat isolated install.ps1 -Cache <original checkout> | Exit 0; 7.8 s installer time; zero inserts and embeddings. |
| Isolated database PRAGMAs and counts | Integrity ok; foreign_keys 1; zero violations; 229 sections and 1471 chunk FTS rows. |
| Shared launcher, bounded HTTP smoke and controlled CTRL_BREAK_EVENT | Vite root 200, API health 200, launcher exit 0. |

No cold-cache network installation, Linux/macOS runtime test, browser interaction
or live evaluation was performed. The supplied evaluation result was preserved.

## Day 4 Phase 2B.2 — frontend upload verification

| Command or check | Actual result |
| --- | --- |
| npm --prefix frontend run typecheck | Passed. |
| npm --prefix frontend run build | Passed; Vite 8.4.4, 138 ms build. |
| Bounded temporary Node/Edge CDP upload smoke against Vite preview and FastAPI | Verified authenticated HTML and PDF uploads, duplicate rejection, invalid extension, oversize and unparseable HTML errors, immediate listing refresh, both keyword searches, exact full provision text, unverified labels and original HTML download. Initial harness attempts timed out on exact non-ASCII button selectors; corrected selector reached all upload checks and the offline research citation, then timed out on a malformed citation reader selector. |
| Separate saved-citation Edge smoke on isolated database | Passed after correcting a download filename assumption: opened exact cited full provision and downloaded original HTML into a fresh download directory. |
| Isolated SQLite inspection | 231 provisions (229 official plus two uploaded), one citation, integrity ok, zero foreign-key violations. |

The isolated database was built from the existing public corpus with new
accounts and fixtures. A deterministic offline provider returned a retrieved
evidence ID for the citation test. No live LLM evaluation, production corpus
changes, index rebuild, backend modifications or dependency additions.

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

| Actual command/check | Result |
| --- | --- |
| From backend, .venv/Scripts/python.exe -m pytest -q | 73 passed in 13.92 s |
| From frontend, npm run typecheck; npm run build | Passed; Vite production build 167 ms |
| Inline Python SHA-256, SQLAlchemy PRAGMAs/counts and semantic load_index/fingerprint | All 19 PDF hashes matched; integrity ok, FK enforcement 1, zero violations, 4 documents, 229 provisions, 1471 chunks, matching FTS counts and index shape (1471, 384) |
| node temporary lexai-accept smoke.mjs <isolated fixture directory> | Two first attempts timed out on HTML download assertion because the first matching button downloaded the PDF. Corrected to select the provision reader; passed on third attempt. Added pin/unpin, PDF printing, saved evaluation and logout checks. |
| Inline isolated database audit | 231 sections, 1 citation, 1 pin, integrity ok, foreign_keys 1, no violations |
| Isolated Windows install.ps1 -Cache <original checkout> | Exit 0 in 7.0 seconds; 1471 vectors reused, zero inserted or embedded |
| Isolated scripts/setup_lexai.py launch with bounded HTTP probes and CTRL_BREAK_EVENT | API /health and frontend root 200; launcher exit 0 |
| git diff v0.3.0 --check; git grep secret-pattern scan; git ls-files | Diff clean; no common provider key/private-key signatures in tracked baseline, no local credentials/databases tracked |
| Inline evaluation metrics recomputation, release artifact SHA-256 and public URL/credential pattern checks | All passed; byte-identical copy in evaluation/ |

No live evaluation or production research write performed.

## Day 5 Phase 1A — source audit verification

| Actual command/check | Result |
|---|---|
| git status --short; git rev-parse HEAD; git tag --points-at HEAD | Clean baseline 86b9c34, v0.4.0 |
| backend/.venv/Scripts/python.exe --version; node --version | Python 3.14.3; Node 24.11.0 |
| Get-FileHash evaluation/result-c3f051c0da374c589aa40812a336b693.json -Algorithm SHA256 | e725e6fceebf0670b3e5716534c5f17b38001859de2ff9796a3d3ec3b3057b4b |
| Inline Python with PyMuPDF, hashlib and difflib | Four original PDF hashes and page counts matched; 17 citation URLs, hashes and physical pages verified. Substantive quotation comparison and case review documented in MANUAL_REVIEW.md. |
| Inline audit document creation and case counts | 20 cases; 13 PASS, 2 PARTIAL, 4 FAIL, 1 PROVIDER FAILURE |

Initial inline JSON read failed due to Windows default cp1252 encoding; corrected
with PYTHONUTF8=1. The first report-generation attempt encountered a missing
citations property on failure records and was corrected to handle absent lists.
Documentation-only phase; no backend/frontend changes or live evaluation.

## Day 5 Phase 1B — evidence selection only

From backend, `.venv/Scripts/python.exe -m pytest tests/test_evidence.py tests/test_knowledge.py tests/test_fts.py -q`
passed **49 tests in 4.90 s**. This includes nine focused source-corpus cases
(six actual/paraphrased questions and three bad-ID repair cases), existing
research citation/refusal checks, and retrieval smoke cases. The test model
is offline; no live accuracy claim. Initial focused checks identified a
lexical-ranking issue with pronouns and a paraphrase verification mismatch;
the corrected selection passed. A separate read-only diagnostic used an old
local SQLite path lacking uploaded_embeddings; the test fixture uses a fresh
schema and existing processed corpus. No production database migration,
corpus/index regeneration or live evaluation was performed.
The preserved evaluation file remains unchanged. `git diff --check` passed.

## Day 5 Phase 1B.2 — false-refusal correction verification

Baseline dd4a1f2. Python 3.14.3 and Node 24.11.0 reused.

From backend, `.venv/Scripts/python.exe -m pytest tests/test_false_refusals.py tests/test_evidence.py tests/test_fts.py tests/test_knowledge.py tests/test_hybrid.py -q`
passed **76 tests in 6.00 s** (25 new false-refusal/multi-source cases and 51
existing evidence/retrieval/research cases). Tests use the existing processed
official corpus imported into isolated test databases and offline mock models.
Early focused runs identified unrecognized loss-of-immunity wording, scope
binding with an intervening article, and a broad multi-document query where
the chosen expected provision was outside the retrieval limit. The supported
multi-source regression using consent-withdrawal ease passed with both
instruments cited. All six unchanged benchmark refusals prevented provider
calls. No live evaluation or dependency/corpus/embedding changes.

## Day 5 Phase 1B.3 — failure diagnostics and final offline checks

Baseline 04d35fd. Reused Python 3.14.3, Node 24.11.0, npm 11.6.1.
No dependencies added.

| Actual command/check | Result |
|---|---|
| From backend, .venv/Scripts/python.exe -m pytest tests/test_failure_diagnostics.py tests/test_knowledge.py tests/test_phase4.py -q | 35 passed in 4.44 s during implementation |
| From backend, .venv/Scripts/python.exe -m pytest tests/test_failure_diagnostics.py -q | 13 passed in 1.88 s, including simulated Q31/Q34 |
| From backend, .venv/Scripts/python.exe -m pytest tests/test_failure_diagnostics.py tests/test_phase4.py tests/test_false_refusals.py -q | 44 passed in 3.94 s; all six refusal cases prevented provider calls |
| From backend, .venv/Scripts/python.exe -m pytest -q | First integration 120 passed in 15.01 s; final 122 passed in 14.45 s |
| From frontend, npm run typecheck; npm run build | Passed; Vite build 200 ms |
| Inline Python SQLAlchemy integrity_check, foreign_keys and foreign_key_check against configured original database | integrity ok; foreign_keys=1; zero foreign-key violations; 4 documents, 229 sections, 1471 chunks, matching FTS counts 229/1471 |
| Inline Python PyMuPDF page counts and SHA-256 across source registry | All 19 original PDFs matched registered hashes, byte sizes and page counts |
| Inline Python processed provision text comparison, load_index, corpus fingerprint and MiniLM file hashes | All 229 texts matched; vector shape (1471, 384); fingerprint 99c395c23392e08e5fa0e8dfb07aad543904ea6aabbc00a73cbb5c6d7ad66187; model and tokenizer hashes matched |
| Get-FileHash of processed corpus, semantic index, preserved evaluation artifact and ground truth before/after verification | All hashes unchanged (below) |
| git diff --check | Passed |

- provisions.jsonl: e7df60ef4bedb644a7d939645bc7a177a9e1fde3a9b1f56481e2c4059e73e1cc
- semantic.npz: 3c9e6a9e4c859f1b6ae3a46e78983f62fe165824f92fa14bc2df4c9fbe0dfbe0
- preserved evaluation: e725e6fceebf0670b3e5716534c5f17b38001859de2ff9796a3d3ec3b3057b4b
- questions.json: 070a22cbff078a07a7d358507d4fa76484bd6f206b512010d1df563c89963d97

Tests use offline mock providers and isolated usage logs. The original
configured database was checked read-only; no migration or index regeneration
was invoked. No live evaluation or live accuracy claim.

## Day 5 Phase 1C — startup verification (2026-12-22)

- `Start-Process powershell ... -File start.ps1` launched the existing servers.
- `Invoke-RestMethod http://127.0.0.1:8000/health -TimeoutSec 8`: status ok, database ok.
- `Invoke-WebRequest http://127.0.0.1:5173 -UseBasicParsing -TimeoutSec 8`: HTTP 200.
- Inline venv Python using Settings, configured_providers, Database, load_index,
  corpus_rows, identities and fingerprint: two eligible providers, 4 documents,
  229 sections and 1,471 chunks (matching FTS counts), foreign keys 1 and zero
  violations, semantic vector shape (1471, 384) and matching corpus fingerprint.
- `Get-NetTCPConnection -State Listen -LocalPort 8000,5173`: both loopback listeners active.
- Chrome opened to frontend URL, showing sign-in and Backend connected.
- Zero users; six threads, six answers, three citations. No model requests,
  browser test automation, research submissions or evaluation run.


## Day 5 final verification — Phases 1, 2, and 4 (2026-12-22)

Baseline commit `4e0832d` (docs head `f2bbdba`). Python 3.14.3, Node 24.11.0, npm 11.6.1.

### Phase 1 — Live Edge browser testing (agent-assisted, isolated SQLite copy)

- Command: launched actual `scripts/setup_lexai.py launch` with `LEXAI_DATABASE_PATH` pointing to an isolated copy of `data/lexai.sqlite3` and live `.env` providers (stdout redirected to file after identifying a Windows stdout pipe buffer deadlock inside the initial test harness; not an application defect).
- Headless Microsoft Edge CDP suite: **23/23 checks passed**, **0 console errors**, **0 page errors**.
- Verified: invalid login error (`Error: Invalid credentials`), valid login, thread creation (`Day 5 Live Verification Matter`), live research answer via Gemini 429 → NVIDIA fallback (`nvidia/nemotron-3.5-lightning-30b-a3b`, 653 ms provider / 1,624 ms wall, 2,371 tokens, exact IT Act s. 66C `#page=26`), pin/unpin, local unsupported refusal (`Insufficient evidence`, 45 ms, `retrieval_insufficient`, separate suggestions), reload persistence (thread, 2 answers, 1 pin), printable note (`window.print` + 53,221-byte PDF), library navigation (4 docs, chapters, provisions), FTS5 search (`66C`), PDF upload (2 provisions, bold headings), HTML upload (1 provision), unverified-source labels, authenticated attachment download, duplicate rejection (HTTP 409), invalid extension client error, unparseable HTML rejection (HTTP 422), evaluation dashboard (3 runs, 40 rows), usage view (4 live rows + configured providers), 390 px mobile responsiveness (`scrollWidth == 390` on Research, Evaluation, Usage, Library), and logout with session token cleared.
- Isolated DB post-check: `integrity_check=ok`, `foreign_key_check=[]`, 6 documents, 232 sections, 1,476 chunks, 2 uploaded sources, 5 uploaded embeddings, 7 threads, 8 answers, 4 citations, 1 user.

### Phase 2 — Final 40-question live evaluation & 20-case PDF audit

- Command: from `backend`, `.venv/Scripts/python.exe evaluate_local.py` (exit 0 in **35.8 s**).
- Artifact: `data/evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json` (copied to `evaluation/`), SHA-256 `6d1f30031ff9c60a5c8ed1358291bb654e73796cf1a1ea22e7660a420701ab66`.
- Results: **31/34 (91.18%) citation accuracy**, **34/34 (100%) retrieval coverage**, **6/6 (100%) correct refusals**, **7/40 (17.5%) refusal rate**, **1 false refusal** (`Q05`), **1 verification failure** (`Q31`, `reason_code: irrelevant_or_insufficient_selection`), **0 provider failures**, **864 ms mean latency**.
- Gemini returned HTTP 429 twice; bounded cooldown + NVIDIA fallback handled all 34 answerable cases. All 6 refusal cases resolved locally with zero provider calls.
- Ground-truth SHA-256 unchanged (`070a22cbff078a07a7d358507d4fa76484bd6f206b512010d1df563c89963d97`). Historical `evaluation/result-c3f051c0da374c589aa40812a336b693.json` unchanged (`e725e6fceebf0670b3e5716534c5f17b38001859de2ff9796a3d3ec3b3057b4b`).
- 20-case PyMuPDF official PDF audit (plus `Q05`/`Q22`): **19 PASS, 0 PARTIAL, 1 FAIL (`Q31`)**; **18/18 citations** checked had `url_ok=True`, `sha_ok=True`, `pages_ok=True`, `pdf_token_cov=1.0000`, `missing=[]`, **0 path errors**.

### Phase 4 — Automated suite, build, integrity, and secret audit

| Check | Actual result |
| --- | --- |
| From `backend`, `.venv/Scripts/python.exe -m pytest -q` | **122 passed in 13.33 s** |
| `npm.cmd run typecheck` (in `frontend`) | Passed (`tsc --noEmit`) |
| `npm.cmd run build` (in `frontend`) | Passed (Vite 8.4.4, `131 ms`) |
| SQLite `data/lexai.sqlite3` PRAGMAs & counts | `integrity_check=ok`, `foreign_keys=1`, `0` violations; 4 docs, 229 sections, 1,471 chunks, matching FTS counts, 6 threads, 6 answers, 3 citations, 0 users |
| Corpus & embedding integrity | 19/19 PDFs matched SHA-256, byte size, and page count; 229 provisions; semantic index `(1471, 384)` float32, fingerprint `99c395c23392e08e5fa0e8dfb07aad543904ea6aabbc00a73cbb5c6d7ad66187`; `model.onnx` & `tokenizer.json` hashes matched `manifest.json` |
| Secret exposure audit | 113 tracked files + `frontend/dist` + final evaluation JSON scanned for 6 regex patterns and all 4 real `.env` API key values: **0 hits** |

### Release archive & clean-extraction verification

- Archive: `release/LexAI-v1.0.0.zip` (**119 files**, **2,666,552 bytes / 2.54 MiB**)
- SHA-256: `eeb6b857623346ee167c1f2c8f7ff68d67b298ccbaf482e33f9cc54d69aef55b`
- Excluded: `.env`, API keys/tokens, `data/lexai.sqlite3`, `data/lexai.usage.log`, `data/raw/`, `backend/.venv`, `frontend/node_modules`, `frontend/dist`, `.git`, `.pytest_cache`, `__pycache__`, `release/`.
- Archive secret scan: 0 hits for all 4 real `.env` API key values and 0 forbidden entries.
- Clean isolated extraction: `install.ps1` (warm pip/npm caches, no `-Cache` flag; fresh venv, `npm ci`, SQLite ingest, downloaded & verified MiniLM ONNX model files, reused 1,471 vectors in 0.547 s) completed with exit 0 in **75.2 s** (external wall time **75.7 s**).
- Extracted DB integrity: `integrity_check=ok`, `fk_violations=0`, 4 docs, 229 sections, 1,471 chunks, matching FTS counts, 0 users.
- Extracted startup check (`scripts/setup_lexai.py launch`): frontend HTTP 200 (LexAI), `POST /auth/login` 200, `/health` 200, `/documents` 200 (4 docs), `/sections/it-act-2000:section:66C` 200, `/search?q=66C` 200 (1 match), semantic `(1471, 384)` matching fingerprint.
