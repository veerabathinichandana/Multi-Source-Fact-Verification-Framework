"""Module 3: multi-source evidence retrieval.

Same three sources, same evidence schema, same SHA-256 integrity hash and credibility weighting as the
original.  Fixes: API key sent in a header (not in the URL), HTTP/API errors are raised so the UI can show
them (original silently returned nothing), missing fields no longer crash, sources run in parallel
(result order is unchanged: Fact-check, News, Wikipedia), and error text is stripped of secrets.
"""
import hashlib
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote_plus

import requests

from .config import FACTCHECK_KEY, HEADERS, TIMEOUT, redact
from .credibility import credibility


def _s(x) -> str:
    return x if isinstance(x, str) else ("" if x is None else str(x))


def _json_or_raise(r):
    """Return r.json(), raising a readable error for HTTP failures / non-JSON replies."""
    try:
        data = r.json()
    except ValueError:
        raise RuntimeError(f"HTTP {r.status_code}, response was not valid JSON")
    if r.status_code >= 400 or (isinstance(data, dict) and "error" in data):
        err = data.get("error", {}) if isinstance(data, dict) else {}
        msg = err.get("message") if isinstance(err, dict) else err
        raise RuntimeError(f"HTTP {r.status_code} {_s(msg)[:200]}".strip())
    return data


def src_factcheck(claim):
    if not FACTCHECK_KEY:
        return []
    r = requests.get(
        "https://factchecktools.googleapis.com/v1alpha1/claims:search",
        params={"query": claim, "pageSize": 8, "languageCode": "en"},
        headers={**HEADERS, "X-Goog-Api-Key": FACTCHECK_KEY}, timeout=TIMEOUT)
    out = []
    for c in _json_or_raise(r).get("claims", []):
        for rev in c.get("claimReview", []):
            out.append({
                "type": "Fact-check", "publisher": _s(rev.get("publisher", {}).get("name", "")),
                "title": _s(rev.get("title") or c.get("text", "")),
                "text": f"Claim: {_s(c.get('text',''))} | Rating: {_s(rev.get('textualRating',''))}",
                "rating": _s(rev.get("textualRating", "")), "url": _s(rev.get("url", "")),
                "date": _s(rev.get("reviewDate", ""))})
    return out


def src_news(claim):
    out, seen, errs, ok = [], set(), [], 0
    for q in (claim[:150], claim[:120] + " fact check"):
        try:
            url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-IN&gl=IN&ceid=IN:en"
            r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except Exception as e:      # one failing query must not discard the other one
            errs.append(redact(e))
            continue
        ok += 1
        n = 0
        for it in root.iter("item"):
            link = it.findtext("link", "")
            if link in seen:
                continue
            seen.add(link)
            src = it.find("source")
            out.append({
                "type": "News", "publisher": _s(src.text if src is not None else ""),
                "title": _s(it.findtext("title", "")), "text": _s(it.findtext("title", "")),
                "rating": "", "url": _s(src.get("url", "") if src is not None else link),
                "link": _s(link), "date": _s(it.findtext("pubDate", ""))})
            n += 1
            if n >= 8:
                break
    if ok == 0 and errs:
        raise RuntimeError(errs[0])
    return out


def src_wiki(claim):
    r = requests.get("https://en.wikipedia.org/w/api.php", params={
        "action": "query", "generator": "search", "gsrsearch": claim[:200], "gsrlimit": 4,
        "prop": "extracts|info", "exintro": 1, "explaintext": 1, "exchars": 700,
        "inprop": "url", "format": "json"}, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    pages = _json_or_raise(r).get("query", {}).get("pages", {}).values()
    return [{"type": "Encyclopedia", "publisher": "Wikipedia", "title": _s(p.get("title", "")),
             "text": _s(p.get("extract", "")), "rating": "", "url": _s(p.get("fullurl", "")), "date": ""}
            for p in pages if p.get("title") and p.get("fullurl")]


SOURCES = (("Fact-check API", src_factcheck), ("Google News RSS", src_news), ("Wikipedia", src_wiki))


def retrieve(claim):
    evidence, errors = [], []

    def call(fn):
        try:
            return fn(claim), None
        except Exception as e:  # one failing source must not break the pipeline
            return [], redact(e)

    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:       # parallel, order preserved
        futures = [(name, pool.submit(call, fn)) for name, fn in SOURCES]
        for name, fut in futures:
            items, err = fut.result()
            evidence += items
            if err:
                errors.append(f"{name}: {err}")
    for e in evidence:  # integrity: SHA-256 fingerprint of retrieved content
        e["sha256"] = hashlib.sha256((e["title"] + e["text"]).encode()).hexdigest()[:16]
        e["credibility"] = credibility(e.get("url", ""))
    return evidence, errors
