"""Source credibility lookup (functions unchanged from original app.py)."""
from urllib.parse import urlparse

from .config import CREDIBILITY, DEFAULT_CRED


def domain_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def credibility(url: str) -> float:
    d = domain_of(url)
    for k, v in CREDIBILITY.items():
        if d == k or d.endswith("." + k):
            return v
    return DEFAULT_CRED
