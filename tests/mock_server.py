"""Launch the REAL app with network + embedding model mocked (TEST ONLY; used by test_browser.py).
Run: streamlit run tests/mock_server.py"""
import os, sys, re, json, hashlib
import numpy as np, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
REPLAY = os.environ.get("MOCK_MODE") == "replay"     # replay real headlines found via web search; verdicts from the REAL rule-based verifier
if REPLAY:
    os.environ.pop("GEMINI_API_KEY", None); os.environ.pop("FACTCHECK_API_KEY", None)
else:
    os.environ.setdefault("GEMINI_API_KEY", "g"); os.environ.setdefault("FACTCHECK_API_KEY", "k")
HOSTILE = os.environ.get("MOCK_HOSTILE") == "1"

class Resp:
    def __init__(s, js=None, content=b"", code=200):
        s._js, s.content, s.status_code, s.headers, s.encoding = js, content, code, {"Content-Type": "text/html"}, "utf-8"
    def json(s): return s._js
    def iter_content(s, n): yield s.content
    def close(s): pass
    def raise_for_status(s): pass
RSS = b"""<rss><channel>
<item><title>Fact check: hot water cure for COVID-19 is a hoax</title><link>https://news.google.com/a</link><pubDate>Mon, 01 Jan 2024</pubDate><source url="https://www.reuters.com">Reuters</source></item>
<item><title>Hot water cures COVID-19 claim is fake, say experts</title><link>https://news.google.com/b</link><pubDate>Tue, 02 Jan 2024</pubDate><source url="https://www.bbc.com">BBC News</source></item></channel></rss>"""
# Real articles found via web search on 3 Dec 2026: (publisher, homepage, title, article link, pubDate)
REAL = {
 "telecom": [
  ("Zee Business", "https://www.zeebiz.com", "9 out of 10 new telecom subscribers in October came from urban India: What TRAI data reveals", "https://www.zeebiz.com/india/news-indias-telecom-subscriber-base-crosses-137-billion-in-october-broadband-users-rise-to-111-billion-trai-406342", ""),
  ("Business News Week", "https://businessnewsweek.in", "India Adds 67.6 Lakh Telecom Connections in October; Broadband Subscribers Top 111 Crore", "https://businessnewsweek.in/business/india-adds-67-6-lakh-telecom-connections-in-october-broadband-subscribers-top-111-crore/", "Wed, 02 Dec 2026"),
  ("Hindusthan Samachar", "https://english.hindusthansamachar.in", "India's Telecom Subscriber Base Surpasses 1.37 Billion in October; Airtel Leads in New Mobile Customer Additions", "https://english.hindusthansamachar.in/Encyc/2026/12/2/TRAI-TELECOM-SUBSCRIBERS-OCTOB.php", "Wed, 02 Dec 2026"),
  ("Business Upturn", "https://businessupturn.com", "TRAI October 2026 subscriber data: Jio, Airtel, Vi, BSNL net additions and market share", "https://businessupturn.com/sectors/telecom/trai-october-data-mobile-base-rises-5-99-million-to-1-305-99-million-as-airtel-adds-2-62-million-users-and-jio-2-57-million/", ""),
  ("Punjab Kesari", "https://english.punjabkesari.com", "India's internet subscriber base crosses 1,133.54 million in July-Sep 2026, up 1.74% QoQ: TRAI", "https://english.punjabkesari.com/business/indias-internet-subscriber-base-crosses-1133-54-million-in-july-sep-2026-up-1-74-qoq-trai", ""),
  ("Telecom (tele.net.in)", "https://tele.net.in", "India adds 19.37 million internet subscriptions in Q2 FY27, says TRAI PIR", "https://tele.net.in/national-news/india-adds-1937-million-internet-subscriptions-in-q2-fy27-says-trai-pir-12858488", "")],
 "rbi": [
  ("India TV", "https://www.indiatvnews.com", "RBI to compensate bank customers up to Rs 25,000 for digital fraud losses", "https://www.indiatvnews.com/technology/news/rbi-to-compensate-bank-customers-up-to-rs-25-000-for-digital-fraud-losses-2026-02-06-1029175", ""),
  ("Deccan Herald", "https://www.deccanherald.com", "Reserve Bank of India to compensate Rs 25,000 to bank customers hit by digital fraud", "https://www.deccanherald.com/business/rbi-announces-rs-25000-compensation-to-bank-customers-hit-by-digital-fraud-3888995", "")],
 "laptop": [
  ("Gulte", "https://www.gulte.com", "Telangana Students To Get Free Laptops", "https://www.gulte.com/shorts/417995/telangana-students-to-get-free-laptops", "Fri, 26 Jun 2026"),
  ("Careers360", "https://news.careers360.com", "Tamil Nadu implements 'Vetri Laptop Scheme' for college students; allocates Rs 2,000 crore", "https://news.careers360.com/tamil-nadu-implements-vetri-laptop-scheme-for-college-students-allocates-rs-2000-crore", "Sat, 07 Nov 2026")],
}
def replay_rss(url):
    from urllib.parse import unquote_plus
    q = unquote_plus(url).lower()
    key = "telecom" if any(w in q for w in ("telephone", "internet subscriber", "broadband", "trai")) else "rbi" if "rbi" in q else "laptop" if "laptop" in q else None
    items = "".join(f"<item><title>{t}</title><link>{l}</link>" + (f"<pubDate>{d}</pubDate>" if d else "") + f"<source url='{h}'>{p}</source></item>" for p, h, t, l, d in REAL.get(key, []))
    return ("<rss><channel>" + items.replace("&", "&amp;") + "</channel></rss>").encode()
DELAY = float(os.environ.get("MOCK_DELAY", "0"))       # slows the mocked network so the loading animation can be screenshotted
import itertools, time
import builtins   # Streamlit re-executes this script on every interaction, so keep the cycle in a persistent place
if os.environ.get("MOCK_CYCLE") == "1" and not hasattr(builtins, "_MOCK_CYCLE"):
    builtins._MOCK_CYCLE = itertools.cycle(["True", "False", "Partially True", "Unverified", "False", "True"])
CYCLE = getattr(builtins, "_MOCK_CYCLE", None)
def get(url, **kw):
    if DELAY: time.sleep(DELAY)
    if REPLAY:
        if "news.google.com" in url: return Resp(content=replay_rss(url))
        if "wikipedia" in url: return Resp({"query": {}})
        raise requests.ConnectionError("unexpected " + url)
    if "factchecktools" in url:
        title = '<img src=x onerror=alert(1)> Hot water COVID-19 cure' if HOSTILE else "Hot water does not cure COVID-19"
        return Resp({"claims": [{"text": "Hot water cures COVID-19", "claimReview": [{"publisher": {"name": "<b>PolitiFact</b>" if HOSTILE else "PolitiFact"}, "title": title, "textualRating": "False", "url": "javascript:alert(1)" if HOSTILE else "https://www.politifact.com/x", "reviewDate": "2024-01-01"}]}]})
    if "news.google.com" in url: return Resp(content=RSS)
    if "wikipedia" in url: return Resp({"query": {"pages": {"1": {"title": "COVID-19 misinformation", "extract": "Misinformation about hot water cure for COVID-19", "fullurl": "https://en.wikipedia.org/wiki/COVID-19_misinformation"}}}})
    raise requests.ConnectionError("unexpected " + url)
class R:
    status_code = 200
    def __init__(s): s.v = next(CYCLE) if CYCLE else "False"      # one verdict per mocked Gemini request
    def json(s): return {"candidates": [{"content": {"parts": [{"text": json.dumps({"verdict": s.v, "confidence": 92, "reasoning": "Evidence [1] and [2] say it is a hoax.", "conflicts": "None", "supporting": [1, 2]})}]}}]}
requests.get = get; requests.post = lambda *a, **k: R()
class FakeST:
    def encode(self, texts, normalize_embeddings=True):
        out = []
        for t in texts:
            v = np.zeros(64)
            for w in re.findall(r"\w+", t.lower()): v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1
            n = np.linalg.norm(v); out.append(v / n if n else v)
        return np.array(out)
import backend.embeddings as emb; emb.load_embedder = lambda: FakeST()
exec(open(os.path.join(ROOT, "app.py"), encoding="utf-8").read())
