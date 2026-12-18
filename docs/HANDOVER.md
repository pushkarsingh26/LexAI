# Day 2 milestone handover

Status: acceptance passed, verified locally on 2026-12-18. See [Day 2 report](DAY_2_REPORT.md).

## Architecture and verified functionality

- React/Vite/TypeScript frontend talks to FastAPI and SQLAlchemy/SQLite. Four verified editions, 229 provisions, 1,471 section-aware chunks; exact recorded offsets and physical PDF references.
- Hybrid RRF combines FTS5/BM25 with pinned MiniLM ONNX CPU vectors. Exact identifiers take priority; semantic failure falls back to FTS5. Existing compatible cache reused.
- The normalized concept evidence gate refuses unsupported questions before generation, returning verified closest sections separately. Strict citation validation enforces verbatim excerpts, metadata and ownership. The citation UI opens the full provision and links to the official physical PDF page.
- Hybrid benchmark: 13/14 strict rankings, all original 11 passed, three paraphrase gates passed. Backend 64 passed; downloader 6 passed; frontend build/typecheck passed. SQLite integrity and index compatibility passed.
- Live audit: Section 66C answer (4.56 s), correct citation opened; Canadian tax refusal (0.47 s), four separate suggestions and zero citations. Temporary harness imposed two-provider-request cap; exact provider and count not captured because server stdout was suppressed.

## Limitations

Safeguards target ranks third. Extractive passages and concept coverage require broader evaluation of contextual completeness and relevance. Some out-of-scope suggestions are weak; missing IDs can yield none. Chunk-level page ranges and four indexed core editions limit scope. Current commencement is not inferred.

## Git and Day 3 starting point

Baseline ad1dbb9 was clean; branch main was nine commits ahead of origin/main. The final audit documentation is the milestone commit tagged v0.2.0, kept locally. Start Day 3 on that tag with existing runtime, cached corpus, indexes and credential configuration. First expand offline retrieval/answerability/adversarial evaluation, then follow the authorized remaining assessment phases. No Day 3 implementation or final 40-question dataset was created.
