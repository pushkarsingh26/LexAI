# Local settings and accounts

Copy .env.example to .env if it does not already exist. Keep the user's existing .env when upgrading. Settings are read at server startup; restart to apply changes.

- LEXAI_LLM_PROVIDER selects Gemini, NVIDIA, Groq or OpenRouter.
- LEXAI_LLM_BASE_URL optionally overrides the primary provider's official HTTPS endpoint on its approved host.
- LEXAI_LLM_MODEL selects the primary model. LEXAI_LLM_FALLBACK_PROVIDERS lists fallback names in order. Use the provider-specific model settings, and confirm free quota before enabling NVIDIA or Groq.
- LEXAI_LLM_TIMEOUT_SECONDS bounds each provider call. LEXAI_RETRIEVAL_LIMIT and LEXAI_RETRIEVAL_CHARS_PER_PROVISION control evidence size.
- API credentials are environment variables described in .env.example. The existing optional Gemini dotenv precedence is preserved.
- LEXAI_SESSION_SECONDS controls bearer session lifetime (default eight hours). Keep deployment on loopback, or use HTTPS for remote access.

From backend, run the existing virtual environment:

    .venv/Scripts/python.exe create_account.py

Enter a unique username and a password of at least 12 characters. The first account securely claims existing unowned research threads and their answers and pins. Subsequent accounts receive empty private workspaces. Passwords use salted scrypt and session tokens are stored in SQLite as hashes. Sign in in the browser and use Sign out to revoke the session. The account command is local operator-only.

The Evaluation page shows saved results and starts a sequential evaluation. From backend, the operator may also run:

    .venv/Scripts/python.exe evaluate_local.py

Resume an interrupted run by adding --resume with the path to its result JSON. Completed cases are skipped. Do not run the CLI and dashboard evaluation concurrently. Result files are local and ignored in Git. The dashboard shows retrieval coverage separately from exact-set generated citation accuracy, with fixed denominators of 34 answerable and six refusal questions.

Usage records are appended to a local database-adjacent .usage.log file. The view displays the latest 500 records, with provider, model, timestamp, status, latency and total tokens if supplied. Request text, credentials and provider response bodies are excluded. Evaluation and usage are shared operational views for authenticated local accounts.
