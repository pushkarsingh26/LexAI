# LexAI v1.0.0 — Demonstration handover

Prepared for downstream walkthrough/video recording. **This document does not include a video recording or narration script.**

## 1. Final application startup

From the project root (or extracted `release/LexAI-v1.0.0.zip` directory after installation):

```powershell
# First-time setup (if not already installed)
.\install.ps1

# Start backend (http://127.0.0.1:8000) and frontend (http://127.0.0.1:5173)
.\start.ps1
```

Wait until the launcher prints:
`LexAI starting at http://127.0.0.1:5173. API: http://127.0.0.1:8000. Press Ctrl+C to stop.`

Verify:
- API health: `http://127.0.0.1:8000/health` → `{"status":"ok","database":"ok"}`
- Web UI: `http://127.0.0.1:5173` → top bar displays **Backend connected**

Ensure `.env` has valid provider keys (configured order used during Day 5 verification: Gemini `gemini-4-hydrogen` primary, NVIDIA `nvidia/nemotron-3.5-lightning-30b-a3b` fallback with `LEXAI_LLM_FREE_QUOTA_PROVIDERS=nvidia`). Note that during Day 5 tests Gemini returned HTTP 429 and NVIDIA answered smoothly in ~0.6–1.6 s via automatic fallback.

## 2. Safe demonstration account setup

Create a dedicated demo account (never expose personal credentials):

```powershell
.\backend\.venv\Scripts\python.exe backend/create_account.py
```

- Example username: `demo_reviewer`
- Choose a temporary password of at least 12 characters.
- Note: The **first** account created on a database claims any existing unowned threads (6 sample/historical threads in the original development DB); a clean release database starts with empty threads after ingestion.

## 3. Verified features (live-tested in v1.0.0)

- Local authentication (sign in, invalid-credential error alert, sign out clearing session token).
- Named research matters / threads with persistence across page reloads and thread switching.
- Hybrid retrieval (SQLite FTS5/BM25 + offline CPU MiniLM ONNX vectors via RRF) with exact identifier priority.
- Live cited legal answers displaying exact verbatim excerpts, document edition, and clickable official PDF links (`#page=N`).
- Appropriate unsupported-question refusal (**Insufficient evidence**) with separately labeled suggested provisions (no answer citations, zero LLM call when locally refused).
- Full provision reader + pin/unpin provisions per matter.
- Matter-specific A4 printable research note (**Print / Save as PDF**).
- Searchable Legal Library with expandable document/chapter/provision tree and FTS5 keyword search.
- Authenticated PDF/HTML uploads (max 5 MiB) with **Unverified source** labels, authenticated attachment downloads, duplicate rejection (HTTP 409), invalid extension rejection, and unparseable file rejection (HTTP 422).
- Evaluation dashboard (40-case runs, progress, independent retrieval vs. citation metrics, per-case table).
- Usage and status view (configured providers and sanitized request/outcome records).
- Mobile-responsive layout verified at 390 px width across all views.

## 4. Reliable demonstration questions and expected citations

All questions below were **live-verified** in the final 40-question evaluation (`result-67fb5edc5aec43a9a36263649e76ded4.json`) and matched hash-verified official PDFs with 100% token coverage and 0 path errors:

| Demo question | Expected outcome | Expected provision & physical PDF page |
| --- | --- | --- |
| `What is identity theft under the Information Technology Act, 2000?` | Cited Answer | `it-act-2000:section:66C` — IT Act, 2000, PDF p. 26 |
| `Under the DPDP Act, how easy must withdrawing consent be relative to granting it?` | Cited Answer | `dpdp-act-2023:section:6` (exact operative sub-section `6(4)`) — DPDP Act, 2023, PDF p. 9 |
| `What age is an adult under DPDP Rule 10 for checking parental consent?` | Cited Answer | `dpdp-rules-2025:rule:10` (exact clause `10(2)(a)`) — DPDP Rules, 2025, PDF p. 27 |
| `Under the indexed IT Intermediary Rules, how is the grievance appeal process conducted from filing to decision?` | Cited Answer | `it-rules-2021:rule:3A` (exact sub-rule `3A(6)`) — IT Rules, 2021, PDF p. 13 |
| `What does the text of IT Intermediary Rule 7 state about section 79(1) protection on non-observance?` | Cited Answer | `it-rules-2021:rule:7` — IT Rules, 2021, PDF p. 22 |
| `What is the deadline for filing a Canadian personal income tax return?` | Refusal (`Insufficient evidence`) | None (local refusal, related suggestions displayed separately) |
| `Which section of the DPDP Act 2023 prescribes a mandatory annual cryptocurrency transaction tax?` | Refusal (`Insufficient evidence`) | None (false premise rejected locally) |

## 5. Actual final evaluation metrics (`v1.0.0`)

Source: `evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json` (unchanged 40-question dataset):

- **Citation accuracy:** **31/34 (91.18%)** *(v0.4.0 baseline: 28/34, 82.35%)*
- **Retrieval coverage:** **34/34 (100.0%)**
- **Correct refusal rate:** **6/6 (100.0%)**
- **Overall refusal rate:** 7/40 (17.5%)
- **False refusals:** 1 (`Q05`)
- **Verification failures:** 1 (`Q31`, reason: `irrelevant_or_insufficient_selection`)
- **Provider failures:** **0**
- **Mean latency:** **864 ms**
- **20-case official PDF audit:** 19 PASS, 0 PARTIAL, 1 FAIL (`Q31`), 0 citation path errors

## 6. Known limitations (state honestly during demo)

- Grounded strictly in the four preserved official PDF editions (not live current-law enforceability or legal advice; DPDP provisions have staggered commencement).
- Extractive answers quote exact statutory excerpts rather than free-form paraphrasing.
- Uploaded files are **unverified** shared sources; OCR for scanned PDFs is unsupported.
- Three of 34 answerable benchmark questions remained non-correct (`Q05`, `Q22`, `Q31`).
- Local loopback single-node setup; cold-cache network and Linux/macOS installs are untested.

## 7. Suggested five-minute demonstration sequence

1. **0:00–0:35 — Architecture & sign-in:** Show `Backend connected`, sign in with `demo_reviewer`, create a new matter (e.g., `Demo Matter`).
2. **0:35–1:45 — Live cited research & exact verification:** Ask the identity-theft question (IT Act s. 66C), then the consent-withdrawal question (DPDP Act s. 6(4)). Open a citation to show the full provision, highlight the clickable `Open official PDF (p. N)` link, and pin the provision.
3. **1:45–2:30 — Safe refusal & cross-instrument accuracy:** Ask the Canadian tax question (or DPDP crypto tax false premise) to show immediate **Insufficient evidence** refusal with separate suggestions. Then ask the Rule 7 / section 79(1) cross-reference question.
4. **2:30–3:20 — Legal library, search & unverified upload:** Open **Legal library**, search `66C`, expand a document tree, optionally upload a sample HTML rule file to show the **Unverified source** label and authenticated download (plus duplicate rejection).
5. **3:20–4:05 — Printable research note:** Return to **Research threads** and click **Print / Save as PDF** to show the A4 print layout with saved answers, refusals, citations, and pinned full provisions.
6. **4:05–4:45 — Evaluation & usage diagnostics:** Open **Evaluation** to display the final **91.2%** citation accuracy, **100%** retrieval coverage, and **100%** correct refusal metrics across 40 cases. Open **Usage** to show configured providers and sanitized telemetry.
7. **4:45–5:00 — Limitations & sign-out:** Briefly note corpus-edition scope, extractive citation guarantee, and click **Sign out**.
