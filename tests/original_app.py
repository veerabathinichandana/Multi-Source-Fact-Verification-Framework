"""
Multi-Source Fact Verification and Trusted News Intelligence Framework
using Retrieval-Augmented AI  --  Phase 2 prototype

Pipeline:
 Input (claim / headline / URL) -> Secure fetch -> Claim extraction
 -> Multi-source retrieval (Fact-check API, Google News RSS, Wikipedia)
 -> Embeddings + FAISS semantic ranking -> Credibility weighting
 -> LLM verification (Gemini) with rule-based fallback -> Verdict + evidence
Run:  streamlit run app.py
"""
import os, re, json, time, hashlib, ipaddress, socket
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, quote_plus

import numpy as np
import requests
import streamlit as st
from bs4 import BeautifulSoup

FACTCHECK_KEY = os.getenv("FACTCHECK_API_KEY", "")   # Google Fact Check Tools API
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")         # Google AI Studio key
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
TIMEOUT = 10
HEADERS = {"User-Agent": "FactVerifyAcademicProject/1.0"}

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


def domain_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def credibility(url: str) -> float:
    d = domain_of(url)
    for k, v in CREDIBILITY.items():
        if d == k or d.endswith("." + k):
            return v
    return DEFAULT_CRED


# ---------- Module 1: Secure source acquisition ----------
def is_safe_url(url: str) -> bool:
    """Block SSRF: only http(s) and only public IP addresses."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    try:
        for info in socket.getaddrinfo(p.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
    except Exception:
        return False
    return True


def fetch_article(url: str):
    if not is_safe_url(url):
        raise ValueError("URL rejected by security check (non-public or invalid).")
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    title = (soup.title.string or "").strip() if soup.title else ""
    paras = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    body = " ".join(x for x in paras if len(x) > 60)[:3000]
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


# ---------- Module 3: Multi-source evidence retrieval ----------
def src_factcheck(claim):
    if not FACTCHECK_KEY:
        return []
    r = requests.get(
        "https://factchecktools.googleapis.com/v1alpha1/claims:search",
        params={"query": claim, "key": FACTCHECK_KEY, "pageSize": 8, "languageCode": "en"},
        headers=HEADERS, timeout=TIMEOUT)
    out = []
    for c in r.json().get("claims", []):
        for rev in c.get("claimReview", []):
            out.append({
                "type": "Fact-check", "publisher": rev.get("publisher", {}).get("name", ""),
                "title": rev.get("title", c.get("text", "")),
                "text": f"Claim: {c.get('text','')} | Rating: {rev.get('textualRating','')}",
                "rating": rev.get("textualRating", ""), "url": rev.get("url", ""),
                "date": rev.get("reviewDate", "")})
    return out


def src_news(claim):
    out, seen = [], set()
    for q in (claim[:150], claim[:120] + " fact check"):
        url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-IN&gl=IN&ceid=IN:en"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        root = ET.fromstring(r.content)
        n = 0
        for it in root.iter("item"):
            link = it.findtext("link", "")
            if link in seen:
                continue
            seen.add(link)
            src = it.find("source")
            out.append({
                "type": "News", "publisher": src.text if src is not None else "",
                "title": it.findtext("title", ""), "text": it.findtext("title", ""),
                "rating": "", "url": src.get("url", "") if src is not None else link,
                "link": link, "date": it.findtext("pubDate", "")})
            n += 1
            if n >= 8:
                break
    return out


def src_wiki(claim):
    r = requests.get("https://en.wikipedia.org/w/api.php", params={
        "action": "query", "generator": "search", "gsrsearch": claim[:200], "gsrlimit": 4,
        "prop": "extracts|info", "exintro": 1, "explaintext": 1, "exchars": 700,
        "inprop": "url", "format": "json"}, headers=HEADERS, timeout=TIMEOUT)
    pages = r.json().get("query", {}).get("pages", {}).values()
    return [{"type": "Encyclopedia", "publisher": "Wikipedia", "title": p["title"],
             "text": p.get("extract", ""), "rating": "", "url": p["fullurl"], "date": ""}
            for p in pages]


def retrieve(claim):
    evidence, errors = [], []
    for name, fn in (("Fact-check API", src_factcheck), ("Google News RSS", src_news),
                     ("Wikipedia", src_wiki)):
        try:
            evidence += fn(claim)
        except Exception as e:  # one failing source must not break the pipeline
            errors.append(f"{name}: {e}")
    for e in evidence:  # integrity: SHA-256 fingerprint of retrieved content
        e["sha256"] = hashlib.sha256((e["title"] + e["text"]).encode()).hexdigest()[:16]
        e["credibility"] = credibility(e.get("url", ""))
    return evidence, errors


# ---------- Module 4: Embeddings + FAISS ranking ----------
@st.cache_resource(show_spinner=False)
def load_embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("all-MiniLM-L6-v2")


def rank(claim, evidence, k=8):
    if not evidence:
        return []
    import faiss
    model = load_embedder()
    docs = [f"{e['title']}. {e['text']}" for e in evidence]
    X = model.encode(docs, normalize_embeddings=True).astype("float32")
    q = model.encode([claim], normalize_embeddings=True).astype("float32")
    index = faiss.IndexFlatIP(X.shape[1])
    index.add(X)
    scores, ids = index.search(q, min(k, len(docs)))
    ranked = []
    for s, i in zip(scores[0], ids[0]):
        e = dict(evidence[i])
        e["similarity"] = float(s)
        e["weight"] = float(s) * e["credibility"]  # relevance x trust
        if e["similarity"] >= 0.30:  # discard off-topic evidence
            ranked.append(e)
    return sorted(ranked, key=lambda x: x["weight"], reverse=True)


# ---------- Module 5: RAG verification (+ fallback) ----------
def llm_verify(claim, ev, model):
    ctx = "\n".join(
        f"[{i+1}] ({e['publisher']}, credibility {e['credibility']:.2f}, {e['type']}, {e['date'][:16]}) "
        f"{e['title']} :: {e['text'][:250]}"
        for i, e in enumerate(ev[:8]))
    prompt = f"""You are a fact-verification assistant. Judge the claim using ONLY the evidence below.
Claim: "{claim}"
Evidence (note: news items are HEADLINES / short snippets, so a headline may omit minor details
such as exact names or counts. Do NOT treat a missing minor detail as a contradiction):
{ctx}

Verdict rubric:
- "True": the core claim is supported by credible sources, or credible outlets report it.
- "Partially True": the core is supported but some details are wrong, exaggerated, only partly
  confirmed (e.g. official confirmation covers a smaller number), or still called alleged/unverified.
- "False": credible fact-checkers or official sources say the claim is false or fake.
- "Unverified": ONLY if no relevant evidence exists, or the evidence does not address the core claim.
Weigh sources by credibility. Mention which evidence numbers you used.
Return strict JSON: {{"verdict":"True|False|Partially True|Unverified",
"confidence":0-100 (confidence in this verdict),"reasoning":"2-4 sentences citing evidence numbers",
"conflicts":"disagreements between sources, or 'None'","supporting":[evidence numbers]}}."""
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        params={"key": GEMINI_KEY}, timeout=(8, 30),
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json",
                                   "temperature": 0.1, "maxOutputTokens": 700}})
    data = r.json()
    if "candidates" not in data:
        raise RuntimeError(f"HTTP {r.status_code}: {json.dumps(data)[:300]}")
    parts = data["candidates"][0]["content"]["parts"]
    txt = "".join(p.get("text", "") for p in parts)
    txt = re.sub(r"^```json|```$", "", txt.strip()).strip()
    return json.loads(txt)


FALSE_WORDS = ("false", "fake", "incorrect", "pants on fire", "misleading", "hoax", "no evidence", "fabricated")
TRUE_WORDS = ("true", "correct", "accurate", "mostly true")
PARTIAL_WORDS = ("half", "partly", "partially", "mixture", "mixed", "needs context", "exaggerat")


CONFIRM_WORDS = ("confirms", "confirmed", "acknowledg", "admits", "officially announced")
HEDGE_WORDS = ("claim", "alleg", "reportedly", "unverified", "suspected", "purported")
DEBUNK_WORDS = ("fake", "debunk", "false", "hoax", "misleading", "not true", "no truth",
                "baseless", "fabricated", "clarif", "rumour", "rumor", "myth", "scam")


def rule_verify(claim, ev):
    """Fallback without LLM: credibility-weighted vote over fact-check ratings and debunk headlines."""
    score = {"True": 0.0, "False": 0.0, "Partially True": 0.0}
    used, hedge = [], 0.0
    for i, e in enumerate(ev, 1):
        if e["similarity"] < 0.45:
            continue
        w = e["weight"]
        r = e["rating"].lower()
        head = e["title"].lower()
        if r:
            if any(x in r for x in PARTIAL_WORDS): score["Partially True"] += w
            elif any(x in r for x in FALSE_WORDS): score["False"] += w
            elif any(x in r for x in TRUE_WORDS): score["True"] += w
            else: continue
        elif e["type"] in ("News", "Fact-check") and any(x in head for x in DEBUNK_WORDS):
            score["False"] += w
        elif e["type"] == "News" and any(x in head for x in CONFIRM_WORDS):
            score["True"] += w
            if any(x in head for x in HEDGE_WORDS): hedge += w
        elif e["type"] == "News" and any(x in head for x in HEDGE_WORDS):
            hedge += w
            continue
        else:
            continue
        used.append(i)
    total = sum(score.values())
    if total == 0:
        return {"verdict": "Unverified", "confidence": 30,
                "reasoning": "No sufficiently relevant fact-check ratings or debunking reports were found.",
                "conflicts": "None", "supporting": []}
    v = top = max(score, key=score.get)
    if v == "True" and hedge > 0.3 * score["True"]:
        v = "Partially True"  # confirmed in part, but reports still call it alleged/unverified
    conflict = "Sources disagree." if sum(1 for x in score.values() if x > 0) > 1 else "None"
    conf = int(min(95, 100 * score[top] / total * min(1.0, 0.5 + 0.15 * len(used))))
    return {"verdict": v, "confidence": conf,
            "reasoning": f"Credibility-weighted vote over {len(used)} relevant source(s) "
                         f"(evidence #{', #'.join(map(str, used))}): "
                         f"{'fact-checkers/news outlets report this claim as false' if v=='False' else ('claim is confirmed in part, but sources still describe parts as alleged/unverified' if v=='Partially True' else 'sources confirm this claim')}. "
                         "(Rule-based mode, no LLM.)",
            "conflicts": conflict, "supporting": used}


@st.cache_data(ttl=3600, show_spinner=False)
def discover_models():
    """Ask the API which Gemini flash models this key can use (lite/fast ones first)."""
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                         params={"key": GEMINI_KEY, "pageSize": 100}, timeout=10)
        names = [m["name"].split("/", 1)[1] for m in r.json().get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])
                 and "flash" in m["name"]
                 and not any(x in m["name"] for x in ("image", "tts", "live", "audio", "embedding", "thinking"))]
    except Exception:
        return []
    return sorted(names, key=lambda n: (0 if "lite" in n else 1, n))


def verify(claim, ev):
    errs = []
    if GEMINI_KEY and ev:
        models = [GEMINI_MODEL] + [m for m in discover_models() if m != GEMINI_MODEL][:3]
        for m in models:
            try:
                return llm_verify(claim, ev, m), f"Gemini RAG ({m})", ""
            except Exception as e:
                errs.append(f"{m}: {str(e)[:120]}")
    err = ("LLM unavailable, using rule-based fallback. Tried -> " + " | ".join(errs)) if errs else ""
    return rule_verify(claim, ev), "Rule-based fallback", err


# ---------- UI ----------
st.set_page_config(page_title="Fact Verification Framework", page_icon="🔍", layout="wide")
st.title("🔍 Multi-Source Fact Verification Framework")
st.caption("Retrieval-Augmented AI | Computer Networks & Security Research Group")

with st.sidebar:
    st.header("System status")
    st.write("Fact-check API:", "✅" if FACTCHECK_KEY else "⚠️ no key")
    st.write("LLM (Gemini):", "✅" if GEMINI_KEY else "⚠️ fallback mode")
    st.write("Embeddings: all-MiniLM-L6-v2 + FAISS")
    st.markdown("**Security controls**\n- SSRF-safe URL fetch\n- Trusted-source registry\n- SHA-256 evidence hashes\n- HTTPS API calls only")

user_input = st.text_area("Enter a claim, headline, article text, or URL", height=110,
                          placeholder="e.g. Drinking hot water cures COVID-19")

if st.button("Verify", type="primary") and user_input.strip():
    text = user_input.strip()
    with st.status("Running verification pipeline...", expanded=True) as status:
        if re.match(r"^https?://", text):
            st.write("1️⃣ Secure fetch of URL")
            try:
                title, body = fetch_article(text)
                text = title or body
                st.write(f"Fetched: {title[:100]}")
                claim = extract_claim(title + ". " + body)
            except Exception as e:
                st.error(str(e)); st.stop()
        else:
            st.write("1️⃣ Input received")
            claim = extract_claim(text)
        st.write(f"2️⃣ Extracted claim: *{claim}*")
        evidence, errors = retrieve(claim)
        st.write(f"3️⃣ Retrieved {len(evidence)} evidence items from multiple sources")
        ranked = rank(claim, evidence)
        st.write("4️⃣ Embedded + ranked with FAISS, weighted by source credibility")
        result, engine, llm_err = verify(claim, ranked)
        st.write(f"5️⃣ Verification done ({engine})")
        status.update(label="Pipeline complete", state="complete")

    for e in errors:
        st.warning(e)
    if llm_err:
        st.error(llm_err)
    st.caption(f"Verification engine: {engine}")

    colors = {"True": "green", "False": "red", "Partially True": "orange", "Unverified": "gray"}
    v = result.get("verdict", "Unverified")
    c1, c2 = st.columns([1, 2])
    c1.markdown(f"### Verdict: :{colors.get(v,'gray')}[{v}]")
    c1.progress(min(int(result.get("confidence", 0)), 100) / 100, text=f"Confidence {result.get('confidence',0)}%")
    c2.markdown(f"**Reasoning:** {result.get('reasoning','')}")
    c2.markdown(f"**Conflicting information:** {result.get('conflicts','None')}")

    st.subheader("Supporting evidence & source references")
    for i, e in enumerate(ranked, 1):
        link = e.get("link") or e["url"]
        with st.expander(f"[{i}] {e['publisher'] or domain_of(e['url'])} — {e['title'][:90]}"):
            st.write(e["text"][:600])
            st.write(f"Type: {e['type']} | Rating: {e['rating'] or '—'} | Date: {e['date'] or '—'}")
            st.write(f"Similarity: {e['similarity']:.2f} | Credibility: {e['credibility']:.2f} | "
                     f"Integrity hash: `{e['sha256']}`")
            st.markdown(f"[Open source]({link})")