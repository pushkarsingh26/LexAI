# Day 4 final acceptance (2026-12-22)

**Status: PASS.** Baseline f2b913f. No new features or live evaluation.

## Verification

| Check | Observed result |
| --- | --- |
| Backend regression | 73 passed in 13.92 s |
| Frontend | Typecheck and production build passed; Vite 8.4.4, 167 ms |
| Original corpus | All 19 registered PDFs match SHA-256; 4 indexed documents, 229 provisions, 1,471 chunks |
| Embedding index | Corpus fingerprint matches SQLite; 1,471 normalized float32 vectors of dimension 384 |
| SQLite | Integrity ok; foreign_keys=1; no foreign-key violations; matching section and chunk FTS counts |
| Edge browser | Authentication, validation, HTML/PDF uploads, duplicate handling, library search, protected download, offline cited research, thread creation, pin/unpin, printable PDF, evaluation dashboard and logout passed |
| Isolated upload database | 231 provisions, one citation, one pin; integrity ok, enforcement 1, no violations |
| Installer and launcher | Isolated existing installation updated from baseline; installer exit 0 in 7.0 s, zero new embeddings; API and frontend HTTP 200; controlled launcher exit 0 |
| Git/security | Day 3 tag to baseline diff check passed; tracked secret-pattern scan found no matches; local credentials and databases excluded |

The original warm-cache fresh Windows installation took 66.5 seconds.
Two initial browser checks selected the PDF download button instead of the
HTML provision reader button. The corrected selector passed in a new
isolated database. Test generation used a deterministic offline provider.

## Recorded evaluation

The original run is preserved byte-for-byte as
[evaluation result](../evaluation/result-c3f051c0da374c589aa40812a336b693.json).
It contains public benchmark questions, citation metadata and excerpts,
provider/model labels, status and latency. Its metrics were recomputed
from the 40 rows. Public source URLs and credential patterns were checked.
SHA-256: e725e6fceebf0670b3e5716534c5f17b38001859de2ff9796a3d3ec3b3057b4b.

| Metric | Result |
| --- | ---: |
| Citation accuracy | 28/34 (82.35%) |
| Retrieval coverage | 34/34 |
| Correct refusals | 6/6 |
| Mean latency | 957 ms |
| Verification failures | 1 |
| Provider failures | 1 |

Six cases failed: Q19 and Q29 returned incorrect citation sets, Q27 and
Q32 were false refusals, Q31 failed verification and Q34 failed at the
provider. The stored failed_cases metric counts the two terminal failures.
Q15 excerpt relevance requires manual review.

## Limitations

- The 66.5-second Windows installation used warm caches. Cold-cache and
  Linux/macOS runtime remain unverified.
- Evaluation used the recorded historical run; six cases failed and Q15
  requires manual review.
- Uploaded documents are unverified sources shared with authorized library
  users. Textual PDFs and supported legal HTML are accepted; OCR is absent.
- Provider generation in the final browser smoke was deterministic and
  offline. No live 40-question evaluation was rerun.
