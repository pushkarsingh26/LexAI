# Technical decisions

- Use the empty supplied workspace as the repository root. Keep the backend and frontend under sibling directories and resolve the shared root `.env` consistently from both.
- Use installed Python and Node runtimes. Pin the entire observed Python environment in `backend/requirements.txt` and pin frontend packages with exact versions and an npm lockfile.
- Bind development servers to loopback and allow the two loopback Vite origins explicitly. Expose only the public API URL to the client through its environment setting.
- Open and verify SQLite during FastAPI lifespan startup, dispose the engine at shutdown, and query SQLite per health request. Enable foreign keys on every new connection and use a session factory for request-scoped database access.
- Return a consistent error envelope with an HTTP status. Write structured application logs to stderr and keep exception details in server logs.
- Use Tailwind through its Vite plugin and system fonts. The landing screen checks the actual API at page load and on demand, with a five-second request timeout.

## Legal section parser

- Use PyMuPDF 1.26.7 for PDF text and coordinates and BeautifulSoup with the standard-library HTML parser. The pinned PDF version avoids the layout and ML dependencies included by the newer package release.
- Read only verified core entries and require their registered checksums. Preserve the supporting and historical instruments separately and carry the registry's legal and verification statuses into the output.
- Store a section, rule, schedule, or appendix as one record. Subsections, labeled clauses, provisos, explanations, exceptions, and illustrations are indexed by parent ID and half-open character offsets within that record. Inline or quoted numbering remains in the extracted text. Chapter and part metadata travel with each section or rule.
- Retain layout text and page-positioned source fragments separately from whitespace-normalized search text. Keep raised source-note calls in the fragments and store editorial footnotes by physical page in a separate file. Extract ruled tables and use fixed page geometry for the unruled tables in the two Acts.
- Validate identifiers against the arrangement where available and use body typography and numbering for the two rulebooks. Keep body headings when the arrangement differs. The report flags missing or duplicate identifiers, unreadable content, and invalid page references before publishing records.
- HTML support covers semantic headings and legal paragraph or list blocks with explicit provision numbers. HTML records omit physical page values. Image-only PDFs and unsupported layouts require manual extraction review.
