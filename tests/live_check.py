"""LIVE end-to-end check: runs the real pipeline (real internet, real MiniLM model, real FAISS, Gemini if a key is set)
on claims with a well-established answer and prints what the system concludes.  Needs internet.  Nothing is mocked.

    python tests/live_check.py             # default claims
    python tests/live_check.py --indian    # the 9 Indian telecom/banking claims in tests/indian_claims.json
    python tests/live_check.py "my claim"  # your own claim(s)

Results depend on live sources, so this REPORTS verdicts and flags disagreements with the expected answer;
it never edits or forces a verdict."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from backend.config import FACTCHECK_KEY, GEMINI_KEY
from backend.verification import run_pipeline

DEFAULTS = [  # (claim, expected verdict or None)
    ("Drinking hot water cures COVID-19", "False"),
    ("5G towers spread the coronavirus", "False"),
    ("Vaccines cause autism", "False"),
    ("The Eiffel Tower is located in Paris", None),
    ("Chandrayaan-3 landed near the Moon's south pole in August 2023", None),
]
if sys.argv[1:] == ["--indian"]:
    import json
    DEFAULTS = [(c["claim"], c["expected"]) for c in json.load(open(os.path.join(ROOT, "tests", "indian_claims.json"), encoding="utf-8"))["claims"]]
    sys.argv = sys.argv[:1]
claims = [(c, None) for c in sys.argv[1:]] or DEFAULTS
print(f"Fact Check key: {'set' if FACTCHECK_KEY else 'NOT set'} | Gemini key: {'set' if GEMINI_KEY else 'NOT set (rule-based fallback)'}\n")
mismatch = 0
for claim, expected in claims:
    t0 = time.time()
    try:
        r = run_pipeline(claim)
    except Exception as e:
        print(f"ERROR  {claim!r}: {type(e).__name__}: {e}\n"); mismatch += 1; continue
    v = r["result"]["verdict"]; flag = ""
    if expected and v != expected: flag = f"  <-- expected {expected}"; mismatch += 1
    print(f"{v:15} {r['result']['confidence']:>3}%  [{r['engine']}] {claim!r}  ({time.time()-t0:.1f}s){flag}")
    print(f"   retrieved={r['retrieved_count']} ranked={len(r['ranked'])}  reasoning: {r['result']['reasoning'][:160]}")
    for e in r["source_errors"]: print("   source warning:", e)
    if r["llm_error"]: print("   engine note:", r["llm_error"][:200])
    print()
print("Done." + (f" {mismatch} item(s) need review." if mismatch else " All results matched expectations."))
