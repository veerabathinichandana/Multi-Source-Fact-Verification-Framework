# Run guide: Multi-Source Fact Verification Framework (Windows / VS Code)

Requires **Python 3.13** (3.10+ should also work) and an internet connection. Streamlit is the only server; no other frontend framework or process is needed.

## 1. Open the project
Extract `Major_Project_Final.zip`, open the `Major Project` folder in VS Code, then open a terminal (**Terminal → New Terminal**, PowerShell).

## 2. Create and activate a virtual environment (recommended)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell blocks the script, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## 3. Install dependencies and start
```powershell
pip install -r requirements.txt
streamlit run app.py
```
The browser opens at http://localhost:8501. The **first verification downloads the `all-MiniLM-L6-v2` embedding model (~90 MB)** from Hugging Face; later runs reuse the local copy.

`requirements.txt` = the original six packages; the only change is `streamlit>=1.50` (needed for the non-deprecated layout API).

## 4. API keys (all OPTIONAL: the app runs without them)
| Variable | Used for | Where to get it | If missing |
|---|---|---|---|
| `FACTCHECK_API_KEY` | Google Fact Check Tools API (fact-check evidence) | Google Cloud Console → enable **Fact Check Tools API** → Credentials → API key | Fact-check source is skipped; News + Wikipedia are still used |
| `GEMINI_API_KEY` | Gemini RAG verification | https://aistudio.google.com/apikey | Original rule-based fallback verifier is used |
| `GEMINI_MODEL` | Gemini model name | any Gemini model name your key can call | Original default is tried first; on failure the app auto-discovers available *flash* models, then falls back to rules |

Keys are read only on the server, sent in HTTP headers (never in URLs), redacted from any error text, and never shown in the UI.

**Option A: PowerShell variables (current terminal only)**
```powershell
$env:FACTCHECK_API_KEY = "your-factcheck-key"
$env:GEMINI_API_KEY    = "your-gemini-key"
$env:GEMINI_MODEL      = "your-model-name"      # optional
streamlit run app.py
```
**Option B: `.env` file** (same folder as `app.py`; real environment variables take priority)
```powershell
Copy-Item .env.example .env
notepad .env
```

## 5. Using the app
Sidebar pages: **Home** (introduction, workflow, technologies) · **Verify Claims** · **Dashboard** · **History** · **About Project**.
* **Verify Claims:** choose *Claim / Headline*, *Article text* or *Article URL*, type or paste the input (or pick one of the 9 sample claims, which only fills the box) and press **Verify Claim**. A 5-stage animation shows the real pipeline progress, then you get the verdict, confidence ring, explanation, conflicting information, source-analysis charts and source-wise evidence cards with links. Evidence can be filtered by source type, searched, or limited to items cited by the verifier. **Copy summary**, **Download report (.txt)**, **Clear result** (keeps history).
* **Dashboard:** totals, verdict counts, donut chart, average confidence, evidence mix, engine usage and recent activity, all computed from the claims you verified in this session.
* **History:** search, filter by verdict, reopen a result, delete one entry, export CSV, **Clear history** (asks for confirmation).
* History and Dashboard live in the browser session: reloading the page resets them (export the CSV first).

## 6. Tests
```powershell
pip install playwright ; playwright install chromium   # only for the optional browser test
python tests/run_all.py                                 # all suites (mocked network, no keys needed)
python tests/live_check.py                              # LIVE check on real claims: needs internet (+ keys if you have them)
python tests/live_check.py --indian                     # LIVE check of the 9 Indian telecom/banking claims (tests/indian_claims.json)
```
`tests/live_check.py` is the one that measures real verdict quality; see `Docs/TEST_RESULTS.md`.

## Project layout
```
app.py                    entry point
backend/                  config, credibility, security, article_extractor, retrieval, embeddings, verification
frontend/                 ui (shell + sidebar), pages, components, styles, icons, stats, samples, report
assets/                   logo.svg/png, favicon, hero.svg, icons/*.svg, generate_assets.py (all local, no external images)
.streamlit/config.toml   .env.example   .gitignore   requirements.txt
tests/                    backend-unchanged proof, regression, per-fix, UI (AppTest), browser (Playwright), live_check, indian_claims.json
Docs/                     original project documents, FRONTEND_REDESIGN.md, CHANGES_AND_BUG_REPORT.md (backend history), TEST_RESULTS.md, screenshots/
```

## Troubleshooting
* **Model-loading error on first verify** → check internet access and that `pip install -r requirements.txt` finished.
* **"<source> unavailable" warnings** → that source failed (network/API/key); the others are still used. Details are in the expander.
* **URL rejected by security check** → only public http(s) URLs on ports 80/443 are fetched (SSRF protection).
