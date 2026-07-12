# AI Product Lab — Streamlit apps

Three Streamlit tools for the AI PM portfolio:

- **📝 PRD Generator** (`pages/1_PRD_Generator.py`) — drafts a full PRD from a
  feature idea + notes, then critiques and scores its own draft.
- **🎫 Jira Story Generator** (`pages/2_Jira_Story_Generator.py`) — breaks a
  feature into INVEST-compliant user stories, exportable as a Jira CSV.
- **📚 RAG Knowledge Assistant** (`pages/3_RAG_Knowledge_Assistant.py`) —
  upload docs, ask grounded questions with citations (TF-IDF retrieval +
  Claude for the answer).

`Home.py` is the app's entry point / landing page linking to all three.

## Where each file came from

The three `pages/*.py` files and the three `logic/*.py` files (plus
`logic/__init__.py`) are the originals you provided. The `common/` folder
(`llm.py`, `json_utils.py`, `ui.py`) was missing from your upload — those
three files were written to match exactly what the page and logic files
expect:

- `common/llm.py` — `chat_completion(system, user)` and `get_provider_info()`,
  wrapping the Anthropic Python SDK, reading the API key from Streamlit
  secrets or env vars.
- `common/json_utils.py` — `extract_json(raw)`, tolerant JSON parsing for
  the critique and story-generation model responses.
- `common/ui.py` — `render_provider_banner()` and `run_with_error_handling()`,
  used by all three pages.

If you have your own originals of these three files, drop them in over
these and everything else keeps working unchanged — the logic modules only
care about the function names and signatures.

## 1. Run it locally

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# then edit .streamlit/secrets.toml and paste in your real Anthropic API key
```

Get a key at https://console.anthropic.com/settings/keys (billing must be
enabled on the account).

```bash
streamlit run Home.py
```

Opens at http://localhost:8501. Without an API key set, the app still loads
and shows a clear warning banner instead of crashing — you'll only hit an
error when you actually click Generate/Ask.

## 2. Deploying so it's live on the internet

Streamlit apps need a real Python process running continuously — this
**cannot** run on GitHub Pages (static files only) or as part of the
Next.js/Vercel site. The right home for this is **Streamlit Community
Cloud**, which is free and built specifically for this:

1. Push this folder to a GitHub repo (see `GITHUB_SETUP.md`).
2. Go to https://share.streamlit.io, sign in with GitHub.
3. Click **New app**, pick this repo, branch `main`, main file path
   `Home.py`.
4. Before/after deploying, open **Settings → Secrets** on the app and paste:
   ```
   ANTHROPIC_API_KEY = "sk-ant-your-real-key"
   ANTHROPIC_MODEL = "claude-sonnet-4-5-20250929"
   ```
5. Deploy. You'll get a URL like `https://your-app-name.streamlit.app`.

Then link to that URL from your portfolio (the AI Lab cards on
aiwithbhuvi.blog / kpbhuvi.github.io, or from the Next.js version's "Try it
live" buttons) — same pattern as pointing to a Vercel-hosted tool, just a
different host.

## 3. Project structure

```
Home.py                          → landing page / multipage entry point
pages/
  1_PRD_Generator.py             → your original
  2_Jira_Story_Generator.py      → your original
  3_RAG_Knowledge_Assistant.py   → your original
logic/
  prd_generator.py               → your original
  jira_story_generator.py        → your original
  rag_assistant.py               → your original
common/
  llm.py                         → written to fill the gap
  json_utils.py                  → written to fill the gap
  ui.py                          → written to fill the gap
.streamlit/
  config.toml                    → theme matching the portfolio's colors
  secrets.toml.example           → copy to secrets.toml, never commit the real one
requirements.txt
```
