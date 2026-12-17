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
