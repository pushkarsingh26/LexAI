# LexAI project instructions

- Read `docs/PROJECT_CONTEXT.md`, `docs/PROGRESS.md`, `docs/DECISIONS.md`, and `docs/TEST_RESULTS.md` before resuming.
- Implement only the authorized phase. Inspect existing files, runtime versions, and Git state before editing. Reuse working code and installations.
- Develop locally on Windows with low memory and GPU usage. Use a Python virtual environment and preserve exact dependency pins and the npm lockfile. Add dependencies when required by the current phase.
- Keep API routes, configuration and database infrastructure, SQLAlchemy models, Pydantic schemas, ingestion, retrieval, and services in their respective packages. Use typed, readable Python and strict TypeScript. Keep the frontend accessible and configure its API URL through the environment.
- Keep Git local. Commit with an existing identity when configured. Keep credentials, local environment files, generated data, and build output out of Git. Avoid unrelated workspace and system changes.
- Bound network calls and smoke tests. Run servers in background processes for verification. Retry a failed operation at most twice, then record unresolved errors and continue independent work.
- Verify changed behavior through normal entry points. Run backend tests, frontend type checking and build, and a real browser-to-API smoke test when changing the foundation. Check SQLite connectivity and foreign-key enforcement when altering database setup.
- Record actual commands and results in `docs/TEST_RESULTS.md`. Update progress, decisions, and the changelog as applicable. Mark work complete only after verification.
