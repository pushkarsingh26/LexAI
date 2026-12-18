# Day 2 Phase 3 handover

Status: complete, verified locally.

- Research retrieval now uses RRF with k=60 and 20 distinct candidates per ranker. Exact section/rule identifiers precede fused results. Document scope, ambiguity and lexical sufficiency checks are retained. Semantic index/model failures fall back to FTS5.
- Chunking is already provision-local. The 1,471 cached vectors were reused.
- Modified files: backend/app/retrieval/{fts,legal,semantic,hybrid}.py, backend/tests/test_hybrid.py, scripts/benchmark_retrieval.py, docs/PROGRESS.md, docs/TEST_RESULTS.md and this handover.
- Tests: 53 passed. FTS5 original smoke 11/11; hybrid original smoke 11/11; paraphrases 2/3 top-1, 3/3 top-4. Hybrid median 13.460 ms; FTS5 median 1.952 ms.
- Blockers: none. Existing sufficiency gate refuses two paraphrases; safeguards paraphrase ranks third.
- Next phase: broader retrieval and answerability evaluation. Preserve the conservative gate pending evaluation.
