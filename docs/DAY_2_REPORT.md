# Day 2 milestone report — 2026-12-18

## Status and acceptance

Day 2 is complete. Starting commit: ad1dbb9.

| Requirement | Result |
| --- | --- |
| Hybrid keyword and offline semantic retrieval | Pass. SQLite FTS5/BM25 and CPU MiniLM, fused through provision-level RRF; exact identifiers retain precedence. |
| Section-aware chunking | Pass. 229 provisions and 1,471 chunks; all chunks match their owning provision slices. |
| Strict clickable verified citations | Pass. Live extractive answer matched authoritative text, persisted its citation and opened Section 66C in Edge. |
| Evidence-based refusal with closest sections | Pass. Unsupported Canadian tax question refused locally with four separate suggestions and zero answer citations. |

## Benchmark and regression

Existing hybrid benchmark (one measured run per case following warm-up): 13/14 strict ranking cases, 17.448 ms median, 39.084 ms p95. All 11 original cases passed. All three paraphrases passed the evidence gate; safeguards ranked expected DPDP Rule 6 third. Backend 64 passed in 8.84 s; downloader 6 passed in 0.28 s; frontend typecheck and production build passed.

SQLite integrity was ok, foreign-key violations zero, enforcement enabled. FTS projections matched all 229 provisions and 1,471 chunks; zero text mismatches. Semantic cache fingerprint matched the corpus; normalized float32 matrix 1,471 × 384. No corpus re-embedding, new dependencies or model downloads.

## Live verification

Production Vite preview and Uvicorn served a real headless Edge browser on loopback. Existing provider configuration was Gemini 4 Hydrogen primary and NVIDIA fallback. A temporary audit harness capped actual provider request attempts at two across the entire session.

- Supported: “What is section 66C of the Information Technology Act, 2000?” answered in 4.56 seconds, citing IT Act Section 66C, physical PDF page 26. Clicking the citation opened the complete correct provision. The official PDF link targeted page 26. Answer 5 persisted with one citation and exact chunk/provision excerpt.
- Unsupported: “What is the deadline for filing a Canadian personal income tax return?” refused in 0.47 seconds. Four suggestions displayed under “Suggested provisions for further research” (IT Act 44, 62, 57 and DPDP Act 29). No quoted citations were rendered or persisted for answer 6. The benchmark confirms the unsupported evidence gate, whose false branch skips generation.
- The launcher suppressed server standard output, so the exact provider identity and attempted-request count were not captured. The enforced cap was two; no other live provider requests were made. The official PDF hyperlink was inspected but no external navigation was attempted.

## Known limitations

The safeguards paraphrase misses strict top-1 ranking. The vocabulary coverage heuristic and extractive validation do not guarantee contextual completeness or legal relevance. Some closest suggestions may be weakly related to out-of-scope questions, and missing identifiers may yield none. Page ranges are chunk-level, the corpus covers four indexed core editions, and current commencement is not inferred. The 14-case benchmark is preliminary.

## Handover

Local milestone commit and intended tag v0.2.0. No push. Day 3 begins from the tagged milestone with broader offline retrieval, answerability, contextual-completeness and adversarial evaluation. Prepare the final evaluation dataset only in its authorized phase. Continue with the remaining product features according to the assessment scope.
