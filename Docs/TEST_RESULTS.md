# Test results (actually executed)

Environment: Linux sandbox, Python 3.12, Streamlit 1.68, faiss-cpu 1.16 (real FAISS), Chromium via Playwright. **No internet access**, so network calls and the MiniLM model are replaced by test doubles *inside the tests only* (`tests/mock_server.py`, mocks in test files). The application code contains no mocks, sample data or hard-coded verdicts.

## `python tests/run_all.py`
```
OK   test_backend_unchanged.py: 10 passed, 0 failed
OK   test_regression_vs_original.py: 6 passed, 0 failed
OK   test_fixes.py: 48 passed, 0 failed
OK   test_ui.py: 55 passed, 0 failed
OK   test_browser.py: 24 passed, 0 failed
```
(= 143 checks; test_regression_vs_original reports one line per identical function/constant group.)

| Suite | What it proves |
|---|---|
| test_backend_unchanged.py | all 8 backend files identical (SHA-256 manifest + byte-compare with the uploaded ZIP); every backend name the frontend imports exists |
| test_regression_vs_original.py | untouched pipeline functions identical to the very first original app.py; constants/registry identical |
| test_fixes.py (48) | backend hardening tests from the previous release still pass on this tree |
| test_ui.py (55) | Home/navigation, text/headline/URL verification, sample claims fill input only, filters/search/cited-only, Clear vs history, validation, unsafe URLs, missing keys, Gemini failure, no evidence, source failure, model failure, **Dashboard counts recomputed from history and matched against the KPI cards**, history search/filter/view/delete/confirm-clear, report + copy text |
| test_browser.py (24) | real Chromium + real Streamlit: hero/illustrations load (no broken images), real clipboard content, downloaded report content, filters, Dashboard numbers, History flows, Clear history confirmation, About page, no JS errors on any page, mobile (390 px) has no horizontal overflow and the workflow stacks, hostile evidence rendered inert |

## Unmocked run
Previous release: real `streamlit run app.py` with no keys and no network showed friendly source warnings and an honest Unverified. The redesign did not change that code path (same `run_pipeline`).

## Screenshots (Docs/screenshots/)
Captured from the running app in Chromium. **They use a replay mock**: Google News replaced by real headlines/URLs found by web search on 3 Dec 2026, Wikipedia empty, no API keys (so the verdicts come from the real rule-based verifier), and a stub embedder instead of MiniLM. Screenshot 11 additionally uses mocked Gemini verdicts that cycle True/False/Partially True/Unverified purely to show the populated dashboard layout; it is not real verification output.
01 home hero · 02 features · 03 workflow + technologies · 04 verify (empty) · 05 verify (loading animation) · 06 verify result · 07 evidence cards · 08 dashboard (replay run) · 09 history · 10 about · 11 dashboard (layout demo, mock verdicts) · 12-13 mobile

## Not tested (please run on your machine)
1. `python tests/live_check.py --indian`: live retrieval, real MiniLM, real FAISS, real Gemini; this is the only test of real verdict quality.
2. Real Gemini / Fact Check calls with your keys and the correct `GEMINI_MODEL`.
3. Windows 10/11 + Python 3.13 installation of torch / faiss-cpu / sentence-transformers.
