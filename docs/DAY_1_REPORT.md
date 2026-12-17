# LexAI v0.1.0 · Day 1 report

- **Status** PASS · 17 December 2026
- **Hours spent** ____
- **Assessment** Cehpoint AI Engineering Intern practical assessment

## Completed work and acceptance

- [x] Collected the official Information Technology Act, 2000 and Digital Personal Data Protection Act, 2023.
- [x] Collected the official DPDP Rules and IT Intermediary Guidelines and Digital Media Ethics Code Rules.
- [x] Built a reproducible parser that preserves section and rule boundaries, schedules, provision IDs, and physical PDF pages.
- [x] Persisted documents, provisions, chunks, research threads, answers, and citations in SQLite.
- [x] Delivered a React research interface with clickable citations, official PDF links, insufficient-evidence responses, and provider error handling.
- [x] Verified a live AI answer and matched its citation and exact excerpt against the original statute.

## Architecture and corpus

FastAPI and SQLAlchemy handle the API and SQLite persistence. The React and Vite frontend sends research questions to the API. A SHA-256-pinned registry supports repeatable official downloads. PyMuPDF and BeautifulSoup handle parsing. Retrieval ranks provisions by exact IDs and lexical relevance. The backend checks model citations against retrieved IDs and literal excerpts before saving the answer.

The corpus contains four core and 15 supporting PDFs. The primary database stores 229 legal provisions and 1,471 chunks. Supporting instruments retain their separate provenance. Foreign-key and integrity checks passed, and stored provision text and chunks matched the processed corpus.

## Actual verification

- **35 backend and 6 downloader tests passed.** Frontend type checking and production build passed. [Verification log](TEST_RESULTS.md)
- Gemini 4 Hydrogen answered the identity-theft question in **7,350 ms**. The browser opened IT Act section 66C, and the saved citation matched physical PDF page 26 and the original text. NVIDIA Nemotron 3.5 Lightning remains the verified fallback, with a **2,996 ms** Phase 5 result. [Official IT Act, page 26](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content#page=26)
- The Gemini 401 came from an inherited process credential. The root-file credential succeeded on the same model metadata endpoint and on live generation. The workspace opts into the explicit root-file source. Neither key was overwritten.

## Lessons learned and limitations

- Check which credential actually reaches the provider before changing models. Keep literal citation validation independent from the model so provider changes preserve the evidence contract.
- The database represents dated official editions. Later amendments, commencement, and current enforceability still require source review. Retrieval is lexical, and access is limited to the local development workflow. [Version notes](CORPUS.md)

## Day 2 plan

Add hybrid retrieval with SQLite FTS5 and local embeddings, then compare it against the Day 1 lexical baseline. Build a small evaluation set covering section lookups, cross-document questions, exact citations, and refusals. Use observed errors to tune ranking and evidence selection.

## Cehpoint portal entry

**What I did today**

I built and audited LexAI v0.1.0, a cited research assistant for Indian IT and data protection law. I collected four official core documents and 15 supporting instruments, parsed 229 provisions, and verified a live Gemini answer that opens the exact citation in Section 66C.

**What I learned or what blocked me**

An inherited API credential overrode the correct project key. I traced the authentication error, fixed credential selection, and verified Gemini and the NVIDIA fallback. I also learned to validate citations independently of the model.

**Plan for next day**

Add hybrid retrieval and benchmark it against the lexical baseline using citation accuracy and refusal cases.
