"""Configuration, constants and the source credibility registry (unchanged from original app.py)."""
import os


def _load_dotenv(path):
    """Optional convenience: read KEY=VALUE lines from a local .env file (stdlib only).
    Real environment variables always win, so the original env-var behaviour is unchanged."""
    try:
        with open(path, encoding="utf-8-sig") as f:   # utf-8-sig: Windows Notepad adds a BOM
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip('"').strip("'")
                    if k and v and k not in os.environ:
                        os.environ[k] = v
    except OSError:
        pass


_load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

FACTCHECK_KEY = os.getenv("FACTCHECK_API_KEY", "")   # Google Fact Check Tools API
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")         # Google AI Studio key
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
TIMEOUT = 10
HEADERS = {"User-Agent": "FactVerifyAcademicProject/1.0"}

# --- hardening limits (added in the bug-fix release) ---
MAX_FETCH_BYTES = 2_000_000      # max HTML bytes read from a user-supplied URL
MAX_REDIRECTS = 5                # redirects are followed manually and re-validated at every hop
MAX_INPUT_CHARS = 10_000         # max characters accepted from the input box
ALLOWED_PORTS = (None, 80, 443)  # user-supplied URLs may only use standard web ports

# ---------- Source credibility registry (security: source validation) ----------
CREDIBILITY = {
    "politifact.com": 0.95, "snopes.com": 0.93, "fullfact.org": 0.95,
    "factcheck.org": 0.95, "reuters.com": 0.92, "apnews.com": 0.92,
    "bbc.com": 0.90, "bbc.co.uk": 0.90, "thehindu.com": 0.85,
    "indianexpress.com": 0.80, "ndtv.com": 0.78, "timesofindia.indiatimes.com": 0.72,
    "theguardian.com": 0.85, "nytimes.com": 0.86, "who.int": 0.97,
    "wikipedia.org": 0.75, "pib.gov.in": 0.97, "rbi.org.in": 0.98,
    "hindustantimes.com": 0.80, "businesstoday.in": 0.78, "altnews.in": 0.90, "boomlive.in": 0.88,
}
DEFAULT_CRED = 0.40


def redact(msg) -> str:
    """Remove API keys from any text that may be shown to the user (e.g. exception messages
    from `requests` embed the full request URL, including ?key=...)."""
    import re
    out = str(msg)
    for secret in (FACTCHECK_KEY, GEMINI_KEY):
        if secret:
            out = out.replace(secret, "***")
    return re.sub(r"(?i)([?&]key=)[^&\s'\")]+", r"\1***", out)
