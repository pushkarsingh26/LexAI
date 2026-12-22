# Day 3 milestone report — 2026-12-22

Status: PASS.

## Delivered

- Phase 1: legal library, named research matters, saved questions and answers, verified citations, refusals and thread-specific pins.
- Phase 2: native Print / Save as PDF action for each matter, using the persisted thread detail and full provision API. A4 print styles hide the workspace and navigation. Notes include generation date, matter title, saved answers, source excerpts and page links, explicit refusals, and authoritative pinned text. Empty matters have explanatory messages.
- Evaluation dataset: 40 unique questions with 34 answer cases (12 IT Act, 10 DPDP Act, 6 DPDP Rules and 6 IT Intermediary Rules) and 6 refusal cases. Each case has an ID, question, category, expected outcome, canonical IDs and rationale. All answer-case evidence excerpts were matched against SQLite authoritative text. Refusals have empty citation expectations.

## Acceptance

68 backend tests passed. Frontend typecheck and production build passed. Headless Edge verified the existing saved cited answer, authoritative pin, official page link, native print invocation, hidden navigation, PDF generation and isolated empty matter. SQLite integrity was ok, foreign-key checks found zero violations and enforcement was enabled. The original corpus and history were preserved; the browser used a temporary backup.

## Limitations and Day 4

The dataset establishes text-grounded expectations for the indexed editions; it does not determine current commencement or enforceability. Model/retrieval performance has yet to be evaluated against these questions. Browser verification used an intercepted print invocation and Chromium PDF generation rather than an interactive system print dialog. Legacy saved responses retain only their recorded metadata. No live LLM calls, corpus processing, downloads, dependency changes, or re-embedding were performed.

Day 4 can consume data/evaluation/questions.json using expected_outcome and expected_provision_ids as ground-truth labels. Keep refusals separate from citation scoring, preserve labels independently of retrieval results, and report actual model and retrieval performance. Day 4 implementation remains deferred.
