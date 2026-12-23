# Evaluation Results, Testing Summary, and Known Limitations

This document summarizes the verified `v1.0.0` evaluation results, methodology, agent-assisted legal source audit, automated test checks, and known limitations.

## 1. Benchmark Dataset

- **Dataset path:** [data/evaluation/questions.json](../data/evaluation/questions.json)
- **SHA-256:** `070a22cbff078a07a7d358507d4fa76484bd6f206b512010d1df563c89963d97`
- **Composition:** **40 text-grounded questions** — **34 answerable** statutory/rule questions across all four indexed official editions and **6 unsupported refusal** cases (out-of-scope jurisdictions, false premises, or absent provisions).
- **Integrity:** Ground truth was **not** modified during `v1.0.0` finalization or submission packaging.

## 2. Final `v1.0.0` Live Evaluation Results

- **Artifact:** [evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json](../evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json) (also present in `data/evaluation/` so the UI **Evaluation** dashboard displays it immediately without API calls)
- **SHA-256:** `6d1f30031ff9c60a5c8ed1358291bb654e73796cf1a1ea22e7660a420701ab66`
- **Baseline comparison artifact:** [evaluation/result-c3f051c0da374c589aa40812a336b693.json](../evaluation/result-c3f051c0da374c589aa40812a336b693.json) (`v0.4.0`, SHA-256 `e725e6fceebf0670b3e5716534c5f17b38001859de2ff9796a3d3ec3b3057b4b`)
- **Runtime:** 35.8 s (sequential execution, live configured providers)

| Metric | `v0.4.0` baseline | `v1.0.0` final | Change |
| --- | ---: | ---: | ---: |
| Completed cases | 40 / 40 | **40 / 40** | — |
| Exact citation-set accuracy (`34` answerable) | 28/34 (82.35%) | **31/34 (91.18%)** | +8.82 pp (+3) |
| Retrieval coverage (`34` answerable) | 34/34 (100.0%) | **34/34 (100.0%)** | 0 |
| Correct refusal rate (`6` refusal cases) | 6/6 (100.0%) | **6/6 (100.0%)** | 0 |
| Overall refusal rate (`40` total) | 8/40 (20.0%) | **7/40 (17.5%)** | -2.5 pp |
| False refusals (`34` answerable) | 2 | **1** (`Q05`) | -1 |
| Verification failures | 1 | **1** (`Q31`) | 0 (now diagnosed) |
| Terminal provider failures | 1 | **0** | -1 |
| Mean latency | 957 ms | **864 ms** | -93 ms |

### Denominator and Metric Definition
- **Citation accuracy** uses a fixed denominator of **34 answerable questions**. A case counts as `correct` only if `status == "answered"` and the returned citation provision ID set equals `expected_provision_ids` **exactly**. False refusals, extra supplemental citations, verification failures, and provider failures all count as incorrect.
- **Retrieval coverage** checks whether `expected_provision_ids` is a subset of retrieved provision IDs (denominator: **34**).
- **Correct refusal rate** checks whether unsupported/false-premise questions return `status == "unsupported"` (denominator: **6**).
- **Important limitation:** Exact citation-set accuracy does **not** by itself measure complete legal answer correctness, statutory interpretation, or current-law enforceability.

### Three Non-Correct Answerable Cases in `v1.0.0`
1. **`Q05` (`unsupported`, false refusal, `nvidia`):** Expected `it-act-2000:section:9`. The provision was retrieved first, but the provider declined to answer.
2. **`Q22` (`answered`, extra citation, `nvidia`):** Expected `dpdp-act-2023:section:15`. Returned exact `dpdp-act-2023:section:15` **plus** supplemental `dpdp-act-2023:section:28` (Board procedure). Both excerpts matched the official PDF verbatim (`pdf_token_cov=1.0000`), but the set was not exact.
3. **`Q31` (`verification_failure`, `reason_code: irrelevant_or_insufficient_selection`, `nvidia`):** Expected `it-rules-2021:rule:6`. Rule 6 was retrieved alongside Rule 4, and the provider's evidence selection failed relevance validation.

## 3. Agent-Assisted Official PDF Legal Audit (20 Cases)

Twenty representative cases spanning all four instruments plus three refusals (`Q01, Q07, Q09, Q13, Q15, Q17, Q19, Q23, Q24, Q25, Q27, Q29, Q30, Q31, Q32, Q33, Q34, Q35, Q37, Q40`) were compared directly against the four hash-verified official PDFs using PyMuPDF:

- **Result (`v1.0.0`):** **19 PASS, 0 PARTIAL, 1 FAIL (`Q31`), 0 PROVIDER FAILURES.**
- **Baseline (`v0.4.0`):** 13 PASS, 2 PARTIAL, 4 FAIL, 1 PROVIDER FAILURE.
- **Citation path accuracy:** 0 path errors across **18 verified citations** (16 in the 20-case set + 2 in `Q22`), each matching registered URL, SHA-256 hash, valid physical PDF page bounds, and `pdf_token_cov=1.0000` (`missing=[]`).
- **Audit limitation:** This was an **agent-assisted automated source audit**, not a human lawyer's review. It verifies text provenance against the four preserved PDF snapshots, not live current-law enforceability or staged commencement dates.

## 4. Verification Summary (`v1.0.0`)

- **Backend tests:** 122 passed (`pytest -q`).
- **Frontend checks:** `tsc --noEmit` and `vite build` passed with zero errors.
- **Browser integration (`v1.0.0` release verification):** 23/23 agent-assisted live Microsoft Edge CDP checks passed across authentication, threads, cited research, official PDF links, local refusal, pinning, A4 printable PDF note, legal library, FTS5 search, PDF/HTML uploads, duplicate/invalid rejections, evaluation dashboard, usage view, `390 px` mobile responsiveness, and sign-out (zero console/page errors). Note: this was automated agent-assisted testing, not human manual testing.
- **Database, corpus & embeddings:** SQLite `integrity_check=ok`, `foreign_keys=1` (0 violations); 4 core documents, 229 provisions, 1,471 chunks, matching FTS5 counts; semantic index `(1471, 384)` float32 L2-normalized with matching corpus fingerprint (`99c395c23392e08e5fa0e8dfb07aad543904ea6aabbc00a73cbb5c6d7ad66187`); pinned `model.onnx` and `tokenizer.json` SHA-256 verified.

## 5. Known Limitations

- Answers are extractive verbatim statutory excerpts rather than paraphrased legal syntheses (intentional trade-off for deterministic verification).
- Corpus reflects four point-in-time official PDF snapshots; staged commencement notifications and subsequent amendments are not tracked automatically.
- Judicial case law and judgments are outside scope.
- User-uploaded documents are labeled **Unverified source** and shared across authenticated local accounts; OCR for scanned PDFs is unsupported.
- Single-node loopback deployment; no bundled TLS/reverse-proxy configuration.
- Cold-cache network installation and Linux/macOS runtime execution have not been timed or verified on actual target machines.
- Cosmetic browser default `favicon.ico` returns HTTP 404.
- Live streaming responses and percentage upload progress bars are not implemented.
