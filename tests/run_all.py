"""Run every test script and write a summary:  python tests/run_all.py"""
import subprocess, sys, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
suites = ["test_backend_unchanged.py", "test_regression_vs_original.py", "test_fixes.py", "test_ui.py", "test_browser.py"]
bad = 0
for s in suites:
    if s == "test_browser.py":
        try: import playwright  # noqa
        except ImportError: print(f"SKIP {s} (playwright not installed)"); continue
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", s)], capture_output=True, text=True, cwd=ROOT)
    lines = [l for l in r.stdout.splitlines() if re.match(r"^(PASS |FAIL )", l)] or [l for l in r.stdout.splitlines() if "PASSED" in l or "IDENTICAL" in l]
    p = sum(l.startswith("PASS") or "IDENTICAL" in l or "PASSED" in l for l in lines); f = sum(l.startswith("FAIL") for l in lines)
    print(f"{'OK  ' if r.returncode == 0 else 'FAIL'} {s}: {p} passed, {f} failed"); bad += r.returncode != 0
    if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:])
sys.exit(1 if bad else 0)
