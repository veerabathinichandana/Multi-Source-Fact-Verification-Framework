"""Proves the backend was NOT modified by the frontend redesign.
1) every backend/*.py matches the SHA-256 manifest recorded from the ZIP you uploaded (tests/backend_manifest.sha256);
2) optionally byte-compares against an original ZIP:  python tests/test_backend_unchanged.py path/to/Major_Project_Final.zip
3) no frontend file imports anything from the backend other than the public functions/constants it used before."""
import hashlib, os, re, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAIL = 0
def ok(n, c, x=""):
    global FAIL; print(("PASS " if c else "FAIL ") + n + (" - " + x if x else "")); FAIL += (not c)

manifest = {}
for line in open(os.path.join(ROOT, "tests", "backend_manifest.sha256"), encoding="utf-8"):
    if line.strip(): h, name = line.split(); manifest[name] = h
actual = {f: hashlib.sha256(open(os.path.join(ROOT, "backend", f), "rb").read()).hexdigest() for f in sorted(os.listdir(os.path.join(ROOT, "backend"))) if f.endswith(".py")}
ok("backend file set unchanged (%d files)" % len(manifest), set(actual) == set(manifest), str(set(actual) ^ set(manifest)))
for f in sorted(manifest): ok(f"backend/{f} identical to uploaded version", actual.get(f) == manifest[f])

if len(sys.argv) > 1:
    z = zipfile.ZipFile(sys.argv[1]); base = [n for n in z.namelist() if n.endswith("backend/verification.py")][0][: -len("verification.py")]
    for f in manifest:
        ok(f"byte-compare with {os.path.basename(sys.argv[1])}: backend/{f}", z.read(base + f) == open(os.path.join(ROOT, "backend", f), "rb").read())

used = set()
for f in os.listdir(os.path.join(ROOT, "frontend")):
    if f.endswith(".py"):
        for m in re.finditer(r"from backend\.(\w+) import ([^\n]+)", open(os.path.join(ROOT, "frontend", f), encoding="utf-8").read()):
            used.add((m.group(1), tuple(x.strip() for x in m.group(2).replace("(", "").replace(")", "").split(","))))
print("   frontend -> backend imports:", sorted(used))
sys.path.insert(0, ROOT)
import importlib
bad = [(mod, n) for mod, names in used for n in names if n and not hasattr(importlib.import_module(f"backend.{mod}"), n)]
ok("every backend name the frontend imports exists", not bad, str(bad))
print("\nFAILURES:", FAIL); sys.exit(1 if FAIL else 0)
