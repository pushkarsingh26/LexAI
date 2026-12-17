# Technical decisions

- Use the empty supplied workspace as the repository root. Keep the backend and frontend under sibling directories and resolve the shared root `.env` consistently from both.
- Use installed Python and Node runtimes. Pin the entire observed Python environment in `backend/requirements.txt` and pin frontend packages with exact versions and an npm lockfile.
- Bind development servers to loopback and allow the two loopback Vite origins explicitly. Expose only the public API URL to the client through its environment setting.
- Open and verify SQLite during FastAPI lifespan startup, dispose the engine at shutdown, and query SQLite per health request. Enable foreign keys on every new connection and use a session factory for request-scoped database access.
- Return a consistent error envelope with an HTTP status. Write structured application logs to stderr and keep exception details in server logs.
- Use Tailwind through its Vite plugin and system fonts. The landing screen checks the actual API at page load and on demand, with a five-second request timeout.
