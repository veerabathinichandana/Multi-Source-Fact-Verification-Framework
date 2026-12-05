"""Module 1 & 2: secure article acquisition and claim extraction (unchanged from original app.py)."""
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .config import HEADERS, MAX_FETCH_BYTES, MAX_REDIRECTS, TIMEOUT
from .security import is_safe_url


def fetch_article(url: str):
    """Securely download an article.  Hardened vs. the original:
    * redirects are followed manually and EVERY hop is re-validated with is_safe_url (SSRF-via-redirect fix),
    * response size is capped, only HTML/text content is accepted,
    * an article with no extractable text is reported instead of silently returning nothing."""
    cur = url
    for _ in range(MAX_REDIRECTS + 1):
        if not is_safe_url(cur):
            raise ValueError("URL rejected by security check (non-public or invalid).")
        r = requests.get(cur, headers=HEADERS, timeout=TIMEOUT, allow_redirects=False, stream=True)
        if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
            cur = urljoin(cur, r.headers["Location"])
            r.close()
            continue
        break
    else:
        raise ValueError("Too many redirects.")
    try:
        r.raise_for_status()
        ctype = (r.headers.get("Content-Type") or "text/html").lower()
        if not any(t in ctype for t in ("html", "text/plain", "xml")):
            raise ValueError(f"Unsupported content type for article extraction: {ctype.split(';')[0]}")
        chunks, size = [], 0
        for chunk in r.iter_content(65536):
            chunks.append(chunk)
            size += len(chunk)
            if size >= MAX_FETCH_BYTES:
                break
        raw = b"".join(chunks)[:MAX_FETCH_BYTES]
        html_text = raw.decode(r.encoding or "utf-8", errors="replace")
    finally:
        r.close()
    soup = BeautifulSoup(html_text, "html.parser")
    title = (soup.title.string or "").strip() if soup.title else ""
    paras = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    body = " ".join(x for x in paras if len(x) > 60)[:3000]
    if not (title or body):
        raise ValueError("No readable article text could be extracted from this page.")
    return title, body


# ---------- Module 2: Claim & metadata extraction ----------
def extract_claim(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    half = len(text) // 2
    if len(text) > 20 and text[:half].strip() == text[half:].strip():
        text = text[:half].strip()  # input was pasted twice
    if len(text) <= 250:
        return text
    sents = re.split(r"(?<=[.!?])\s+", text)
    # pick first sentence containing a number/named entity-like token
    for s in sents:
        if re.search(r"\d|[A-Z][a-z]+ [A-Z][a-z]+", s) and 30 < len(s) < 300:
            return s
    return sents[0][:300]
