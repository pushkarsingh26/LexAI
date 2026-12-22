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

## Legal knowledge base

- Use the existing configured SQLite file and SQLAlchemy session factory. FastAPI startup and the CLI create the Phase 4 tables if needed. SQLite foreign keys are enabled on every connection.
- Import the four verified core editions and retain the entire associated source registry entries as document metadata. Store the parser's exact provision text and original provenance, including physical pages, fragments, source digests, status fields, and component offsets. Supporting and historical documents remain in the source registry.
- Keep one full-text chunk per provision and one chunk per indexed component. Component text is an exact slice of its owning provision. Full-text chunks preserve context outside labeled components. Overlap between the two is intentional.
- Serialize corpus writes with a SQLite immediate transaction. Identical records are reused without writes. Conflicting snapshots fail and roll back, so a changed source edition requires an explicit update workflow.
- Keep citation references keyed to provisions. When an answer cites a chunk, the database also enforces that the chunk belongs to the cited provision. Thread and answer tables are ready for later application features.

## Cited research

- Use one REST client for Gemini and OpenAI-compatible providers. Resolve the official endpoint and a free-tier-compatible Gemini model by default. Require explicit fallback configuration. Limit OpenRouter to free routing and require confirmed free quota for configured Groq or NVIDIA models.
- Rank verified provisions with document scope, explicit section and rule IDs, and corpus-weighted keyword matches. Select at most one bounded chunk per provision and deduplicate excerpts. Return a local refusal when retrieval lacks credible evidence.
- Send statutory text as untrusted data. Validate the structured response against retrieved IDs and literal chunk excerpts, reject links and uncited numbered provisions in generated prose, and allow one repair. Provider failures and invalid responses use separate HTTP errors.
- Create a thread and answer for each completed question. Save validated excerpts with citations in the same transaction and add the nullable excerpt column to existing SQLite databases at startup.

## Day 1 provider audit

- Keep process-environment precedence by default. Allow an explicit root `.env` credential source for Gemini only. The audited workspace opts in because the inherited process credential fails authentication and the file credential succeeds, with both values preserved.
- Use Gemini 4 Hydrogen as the default Gemini model after verifying free-tier eligibility, project model access, and live generation. Keep the already-verified NVIDIA endpoint as fallback and retain the optional Groq and OpenRouter adapters. [Google pricing](https://aistudio.google.com/docs/pricing#gemini-4-hydrogen)
- Skip a provider for the remainder of the backend process after HTTP 401 or 403. Temporary errors remain eligible for fallback and for a later request. Restart the backend after fixing credentials.

## Day 2 keyword retrieval

- Build FTS5 projections of verified documents' provisions and chunks with the SQLite Porter and unicode61 tokenizer. Index document titles, legal identifiers, headings and text. Use weighted BM25 with priority for identifiers and headings.
- Keep exact legal identifiers ahead of BM25 candidates. When a number has multiple possible Acts or rules and the document is unspecified, return candidates with insufficient evidence. Missing identifiers also refuse.
- Construct bounded MATCH expressions from quoted alphanumeric keywords and bind them as SQL parameters. Apply the existing relevance coverage guard to refuse weak keyword evidence.
- Select original chunks and bounded literal excerpts after ranking. Preserve the source URL, digest, edition, and physical page references from the authoritative database.
- Refresh derived indexes at schema initialization and in the existing immediate corpus-import transaction. Rebuilding does not write to authoritative corpus, answer, or citation tables. The Day 1 lexical implementation remains available for baseline comparisons.

## Day 2 local semantic retrieval

- Use the official pinned all-MiniLM-L6-v2 ONNX export with CPUExecutionProvider, two inference threads, 16-record batches, model tokenizer, 256-token truncation, mean pooling and normalization. This avoids a GPU or PyTorch dependency.
- Persist normalized float32 vectors with chunk IDs, owning provision IDs, per-record text hashes, a corpus fingerprint and model revision in an atomic local NPZ archive. A repeat build reuses unchanged vectors.
- Validate cache and corpus compatibility before semantic scoring. Return deterministic cosine-ranked chunk IDs separately from FTS5 to support later hybrid fusion. Semantic ranking alone does not establish that a legal question is answerable.

## Day 2 strict citation validation

- Restrict generated answers to exact cited passages joined in citation order. Independently resolve the retrieved provision, owning chunk and verified document from SQLite, compare metadata and require exact text membership. Preserve existing bounded repair and failure handling. This trades paraphrase support for deterministic verification; relevance and contextual completeness remain evaluation concerns.

## Day 2 evidence sufficiency

- Require all normalized topical terms in a candidate heading and excerpt, using a small statutory vocabulary mapping. Additional terms accompanying explicit IDs must be covered by those provisions. Ranking and exact citation validation remain separate from the coverage heuristic. Related verified references are suggestions on refusal and are not persisted as answer citations.

## Day 3 Phase 1 legal library and threads

- Reuse authoritative provision IDs and FTS5 ranking independently of the research answerability gate. Display part/chapter metadata when present.
- Preserve the original question-only research API. Explicit thread IDs append new verified answers to the selected matter. Legacy history is reconstructed from stored answers and citation metadata.
- Add answer details as nullable JSON and a composite-primary-key provision pin table. SQL conflict handling makes duplicate pin requests idempotent. Matter-scoped queries keep separate histories and pin lists.

## Day 4 Phase 1

- Use the existing production retrieval, provider fallback and citation validator for evaluation, with persistence of research answers disabled. Save each evaluated case atomically to a local result file. The fixed 34-answer and six-refusal denominators include failures.
- Allow scoped, unambiguous statutory questions with partial substantive concept overlap to reach the provider. Preserve strict canonical-identifier checks, unsupported named-location qualifiers and unscoped concept coverage. The provider still must refuse unsupported questions and its exact quotations must pass authoritative validation.
- Use local operator account creation, salted scrypt password hashing and opaque expiring bearer sessions with only token hashes stored in SQLite. The first account claims legacy unowned threads atomically; subsequent accounts receive no legacy data.
- Keep evaluation and provider usage operational views authenticated. Provider requests use bounded timeouts and fallback; rate limits trigger a 30-second cooldown per provider in a running backend process. Record only provider metadata, latency, status and actually supplied token counts in the local usage log.
