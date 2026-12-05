# Changes, fixes and remaining limitations

## Architecture (unchanged pipeline)
Input → secure fetch → claim extraction → retrieval (Fact Check API, Google News RSS, Wikipedia) → MiniLM embeddings + FAISS ranking (threshold 0.30) → credibility weighting → Gemini RAG verdict → rule-based fallback (similarity ≥ 0.45) → verdict + evidence.
Untouched and structurally identical to the original (checked by AST comparison): `domain_of`, `credibility`, `extract_claim`, `load_embedder`, `rank`. Identical constants: credibility registry + scores, DEFAULT_CRED, TIMEOUT, HEADERS, GEMINI_MODEL default, env-var names, all rule-based word lists, verdict categories, Gemini rubric text and generationConfig.

## Bugs fixed (all re-tested; see Docs/TEST_RESULTS.md)
| # | Area | Problem in the original | Fix |
|---|---|---|---|
| 1 | rule_verify | Ratings "Not true", "Untrue", "Inaccurate", "Not accurate", "Not correct" were counted as **True** | Negated phrases (`NEGATED_TRUE_WORDS`) now count as False; all other ratings behave exactly as before |
| 2 | Security | SSRF through redirects: only the first URL was validated | Redirects followed manually, **every hop** re-validated, max 5 |
| 3 | Security | `is_safe_url` accepted odd ports, embedded credentials, `::ffff:127.0.0.1`, multicast/unspecified | All rejected; only ports 80/443 |
| 4 | Security | Unbounded download / any content type | 2 MB cap, HTML/text only, "no readable text" reported |
| 5 | Security | **API keys leaked** in URLs and (via `requests` exception text) in on-screen errors | Keys sent in `X-Goog-Api-Key` headers; `redact()` strips secrets from all displayed errors |
| 6 | Security | Prompt injection through evidence text | Control chars/newlines flattened, fields length-limited, evidence declared untrusted in the prompt (rubric text itself unchanged) |
| 7 | Gemini | Any JSON accepted: invalid verdicts/confidence/citations reached the UI | `normalize_llm_result` validates verdict ∈ 4 categories, confidence 0–100, evidence numbers exist; invalid → next model / rule-based fallback (error shown) |
| 8 | Gemini | `discover_models` cached a failure (`[]`) for 1 hour | Failures are no longer cached |
| 9 | Retrieval | Fact Check / Wikipedia HTTP errors silently returned nothing | Raised and shown as warnings |
| 10 | Retrieval | One failed news query discarded both; missing fields (`fullurl`, `date=None`) crashed | Per-query resilience; malformed items skipped; fields normalised |
| 11 | Performance | Sources queried one after another (up to ~40 s) | Queried in parallel; evidence order unchanged |
| 12 | Input | `http://x some words` was treated as a URL; no length limit; empty input not reported | URL only if no whitespace; 10 000-char limit; clear messages |
| 13 | UI | Deprecated `use_container_width`/`components.html` (removed in newer Streamlit) | `width="stretch"`, `st.iframe` with fallback |
| 14 | UI | Progress text rendered as markdown; raw urllib3 error dumps; filters not reset by Clear; unbounded history; status stuck "running" on errors | `st.text`; friendly one-line source errors + technical-details expander; Clear resets filters; history capped at 50; status shows error state |
| 15 | Config | `.env` with Windows BOM would corrupt the first key name | Read as `utf-8-sig` |

## Features added in the first release (still present)
Dashboard UI, session history, evidence filter + search, TXT report, copy-summary, 3 charts, Clear / Clear history, frontend/backend split.

## Remaining limitations (honest list)
* **Live behaviour was not testable in the build environment** (no internet): real Google News / Wikipedia / Fact Check / Gemini responses, the real MiniLM model, and verdict accuracy on real claims were **not** run by me. `tests/live_check.py` does this on your machine.
* Not run on Windows or Python 3.13 (built/tested on Linux, Python 3.12).
* `GEMINI_MODEL` default `gemini-3.8-flash` is unchanged and unverified; if it is not valid for your key the app logs the failure, auto-discovers a flash model and continues. Set `GEMINI_MODEL` to a model you know works.
* DNS-rebinding between the safety check and the actual connection cannot be fully closed with `requests` (each hop is checked, but the OS resolves again at connect time).
* Google News gives headlines only, so verdicts rely on headline evidence; the rule-based fallback is a keyword heuristic (English only) and is deliberately conservative.
* SHA-256 values are integrity fingerprints, not tamper-proof signatures. History is per browser session only (no database). Report format is TXT (no PDF library added).
