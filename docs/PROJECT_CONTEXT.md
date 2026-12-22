# Project context

LexAI is the **Cited Legal Research Assistant for Indian IT and Data Protection Law**. It is a five-day practical assessment for the Cehpoint AI Engineering Intern position.

The final application must ingest official legal documents, parse them by legal section, retrieve evidence with hybrid search, and ground LLM answers in that evidence with exact citations. It must refuse unsupported questions and provide a document library, saved research threads, pinned sections, printable research notes, authentication, evaluation, and one-command installation.

## Architecture

- React, Vite, TypeScript, and Tailwind provide the local web client. It talks to FastAPI through a configured API base URL and restricted development CORS.
- FastAPI uses Pydantic for configuration and API schemas. SQLAlchemy owns the SQLite engine and sessions. Pytest checks the health and database behavior.
- Source material belongs in `data/raw`, derived data in `data/processed`, and evaluation material in `evaluation`. Later work is expected to use PyMuPDF, BeautifulSoup, MiniLM embeddings, NumPy, SQLite FTS5, and configurable LLM APIs.
- Development is local on Windows 11 with 8 GB RAM and 4 GB GPU VRAM. Phase 1 runs on the CPU and requires no API credentials.

## Day 1 phases

1. Project foundation.
2. Official legal data collection.
3. Legal section parser.
4. Database implementation.
5. Basic cited RAG and frontend.
6. Testing, audit and reporting.

The brief specifies the final assessment capabilities and Day 1 phases. Individual Days 2–5 milestones remain to be scheduled.

## Day 2 implemented architecture

The four verified core editions are indexed in SQLite as 229 provisions and 1,471 parent-bounded full or component chunks. Hybrid retrieval combines SQLite FTS5/BM25 and normalized CPU MiniLM ONNX vectors through provision-level reciprocal rank fusion, preserving exact identifier priority and keyword fallback. The evidence gate checks normalized statutory concepts before generation. FastAPI validates each extractive answer against retrieved and authoritative text and metadata; React opens full provisions and presents refusal suggestions separately. The local semantic index is fingerprinted and compatible with the existing corpus.

Day 2 acceptance passed on 2026-12-18. See [Day 2 report](DAY_2_REPORT.md). Day 3 starts with broader offline answerability, contextual completeness, retrieval and adversarial evaluation.

## Day 3 Phase 1 implemented architecture

The library exposes provision summaries and FTS5 search alongside existing exact provision reads. Research accepts an optional existing thread ID and persists verified citations in the existing tables. A nullable JSON answer details column retains status, refusal suggestions and response metadata for new entries. A foreign-keyed composite-primary-key pin table stores unique provisions within each matter. React adds a workspace thread selector, history, pinned provisions and library navigation using the existing API base and styles.

Day 3 Phase 1 passed on 2026-12-22. See [handover](HANDOVER.md) for the next authorized phase starting point.

## Day 4 Phase 1 architecture

Evaluation runs the same retriever and answer validator as research without creating private threads. It reports exact expected citation-set accuracy and independent retrieval coverage, with persisted per-question outcomes and progress. The authenticated frontend adds evaluation and usage navigation.

SQLite now has users and expiring hashed-token sessions, plus a nullable owner foreign key on existing research threads. The initial account setup safely assigns unowned legacy history and pins. The existing library and private research routes require authentication. Provider configuration and initial-account setup are documented in [Local settings](LOCAL_SETTINGS.md).
