"""Frontend scenarios via streamlit.testing AppTest against the REAL backend code.
Network + embedding model are MOCKED inside tests only (sandbox has no internet). The app contains no mocks."""
import os, sys, re, json, hashlib, itertools
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from streamlit.testing.v1 import AppTest
import requests

class Resp:
    def __init__(s, js=None, content=b"", text="", code=200, headers=None):
        s._js, s.content, s.text, s.status_code = js, content, text, code
        s.headers = headers or {"Content-Type": "text/html; charset=utf-8"}; s.encoding = "utf-8"
        if text and not content: s.content = text.encode()
    def json(s): return s._js
    def iter_content(s, n): yield s.content
    def close(s): pass
    def raise_for_status(s):
        if s.status_code >= 400: raise requests.HTTPError(f"HTTP {s.status_code}")
RSS = b"""<rss><channel>
<item><title>Fact check: hot water cure for COVID-19 is a hoax</title><link>https://news.google.com/a</link><pubDate>Mon, 01 Jan 2024</pubDate><source url="https://www.reuters.com">Reuters</source></item>
<item><title>Hot water cures COVID-19 claim is fake, say experts</title><link>https://news.google.com/b</link><pubDate>Tue, 02 Jan 2024</pubDate><source url="https://www.bbc.com">BBC News</source></item>
</channel></rss>"""
class FakeST:
    def encode(self, texts, normalize_embeddings=True):
        out = []
        for t in texts:
            v = np.zeros(64)
            for w in re.findall(r"\w+", t.lower()): v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1
            n = np.linalg.norm(v); out.append(v / n if n else v)
        return np.array(out)
def make_get(fail=None, empty=False):
    def get(url, **kw):
        if fail and fail in url: raise requests.ConnectionError(f"mock network failure for {fail}")
        if "factchecktools" in url:
            return Resp({"claims": [{"text": "Hot water cures COVID-19", "claimReview": [{"publisher": {"name": "PolitiFact"}, "title": "Hot water does not cure COVID-19", "textualRating": "False", "url": "https://www.politifact.com/x", "reviewDate": "2024-01-01"}]}]})
        if "news.google.com" in url: return Resp(content=b"<rss><channel></channel></rss>" if empty else RSS)
        if "wikipedia" in url:
            return Resp({"query": {"pages": {} if empty else {"1": {"title": "COVID-19 misinformation", "extract": "Misinformation about hot water cure for COVID-19", "fullurl": "https://en.wikipedia.org/wiki/COVID-19_misinformation"}}}})
        if url.startswith("https://example-news.test"):
            return Resp(text="<html><title>Hot water cures COVID-19, says viral post</title><p>" + ("Viral posts claim drinking hot water cures COVID-19 completely. " * 3) + "</p></html>")
        raise AssertionError("unexpected url " + url)
    return get
VERDICT_CYCLE = itertools.cycle(["True", "False", "Partially True", "Unverified", "False"])
def gem_post(url, **kw):
    v = next(VERDICT_CYCLE)
    class R:
        status_code = 200
        def json(s): return {"candidates": [{"content": {"parts": [{"text": json.dumps({"verdict": v, "confidence": 80, "reasoning": "Evidence [1] and [2] say so.", "conflicts": "None", "supporting": [1, 2]})}]}}]}
    return R()
def gem_down(url, **kw):
    class R:
        status_code = 403
        def json(s): return {"error": {"message": "API key invalid"}}
    return R()

def fresh(env, getfn, post=None, embed=True):
    for k in ("FACTCHECK_API_KEY", "GEMINI_API_KEY"): os.environ.pop(k, None)
    os.environ.update(env)
    for m in [m for m in list(sys.modules) if m.startswith(("backend", "frontend"))]: del sys.modules[m]
    import streamlit as st; st.cache_resource.clear(); st.cache_data.clear()
    requests.get = getfn
    if post: requests.post = post
    import backend.embeddings as emb; emb.load_embedder = (lambda: FakeST()) if embed else (lambda: (_ for _ in ()).throw(OSError("cannot load model")))
    import backend.security as sec, backend.article_extractor as ae
    ae.is_safe_url = lambda u: True if u.startswith("https://example-news.test") else sec.is_safe_url(u)
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60); at.session_state["page"] = "Verify Claims"; return at.run()
def verify(at, text, mode="Claim / Headline"):
    at.radio(key="input_mode").set_value(mode); at.text_area(key="claim_input").set_value(text); at.button(key="verify_btn").click(); return at.run()
def blob(at):
    parts = []
    for coll in (at.markdown, at.warning, at.error, at.info, at.caption, at.expander): parts += [str(getattr(x, "value", getattr(x, "label", ""))) for x in coll]
    return "\n".join(parts)
cards = lambda x: re.findall(r'<span class="ev-pub">\[\d+\] ([^<]+)</span>', x)
FAIL = 0
def ok(name, cond, extra=""):
    global FAIL
    print(("PASS " if cond else "FAIL ") + name + (" - " + extra if extra else "")); FAIL += (not cond)
BOTH = {"FACTCHECK_API_KEY": "k", "GEMINI_API_KEY": "g"}

# ---- Home / navigation
for k in ("FACTCHECK_API_KEY", "GEMINI_API_KEY"): os.environ.pop(k, None)
for m in [m for m in list(sys.modules) if m.startswith(("backend", "frontend"))]: del sys.modules[m]
at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60).run(); b = blob(at)
ok("H1 Home is the landing page with hero, objectives, features, workflow, technologies", all(s in b for s in ["Verify claims with", "Project objectives", "Key features", "How it works", "Technologies used", "Claim Input", "Final Verdict", "FAISS"]) and not at.exception)
ok("H2 hero uses a local data-URI illustration (no external image links)", "data:image/svg+xml;base64" in b and "http://" not in re.sub(r"https?://(www\.)?(example|fonts)[^\"')]*", "", " ".join(re.findall(r'<img[^>]+>', b))))
at.button(key="hero_cta").click().run(); ok("H3 'Start verifying' opens Verify Claims", at.session_state.page == "Verify Claims" and "Input type" in blob(at))
for name in ["Home", "Verify Claims", "Dashboard", "History", "About Project"]:
    at.button(key=f"nav_{name}").click().run(); ok(f"H4 sidebar nav -> {name}", at.session_state.page == name and not at.exception)
b = blob(at); ok("H5 About page: objectives, methodology, architecture, technologies", all(s in b for s in ["Objectives", "Methodology", "Architecture", "Technologies", "Limitations"]))

# ---- Verify: text claim, Gemini path
at = fresh(BOTH, make_get(), post=gem_post); at.session_state["claim_input"] = ""
at = verify(at, "Drinking hot water cures COVID-19"); b = blob(at)
v1 = at.session_state.current["result"]["verdict"]
ok("V1 verdict card, explanation, conflicts, claim, evidence cards, charts rendered from backend result", all(s in b for s in ["Final verdict", "Verification explanation", "Conflicting information", "Original claim", "Source analysis"]) and cards(b) and not at.exception, f"verdict={v1}")
ok("V2 all 3 source categories distinguished", all(s in b for s in ["FACT-CHECK", "NEWS", "ENCYCLOPEDIA"]))
ok("V3 displayed verdict equals backend verdict", f'<div class="v">{v1}</div>' in b)
ok("V4 confidence/cited evidence badges come from backend result", "Confidence" in b and "CITED BY VERIFIER" in b and "NOT CITED" in b)
ok("V5 download + history written", len(at.get("download_button")) == 1 and len(at.session_state.history) == 1)

# ---- sample claims fill input only
from frontend.samples import SAMPLES
at = fresh({}, make_get()); at.selectbox(key="sample_pick").set_value(SAMPLES[0][0]).run()
ok("S1 sample selection fills the input box", at.text_area(key="claim_input").value == SAMPLES[0][1])
ok("S2 sample selection alone shows NO verdict and runs nothing", at.session_state.current is None and "Final verdict" not in blob(at) and len(at.session_state.history) == 0)
ok("S3 sample list holds 9 claims and no expected-verdict fields", len(SAMPLES) == 9 and all(len(s) == 2 for s in SAMPLES))

# ---- filters / cited-only / search
at = fresh(BOTH, make_get(), post=gem_post); at = verify(at, "Drinking hot water cures COVID-19")
n_all = len(cards(blob(at)))
at.radio(key="ev_filter").set_value("Fact-check").run(); c = cards(blob(at)); ok("F1 filter Fact-check only", c == ["PolitiFact"], str(c))
at.radio(key="ev_filter").set_value("News").run(); ok("F2 filter News only", set(cards(blob(at))) <= {"Reuters", "BBC News"} and cards(blob(at)))
at.radio(key="ev_filter").set_value("Encyclopedia").run(); ok("F3 filter Encyclopedia only", cards(blob(at)) == ["Wikipedia"])
at.radio(key="ev_filter").set_value("All sources").run(); at.text_input(key="ev_search").set_value("bbc").run(); ok("F4 search by publisher", cards(blob(at)) == ["BBC News"])
at.text_input(key="ev_search").set_value("misinformation").run(); ok("F5 search by title", cards(blob(at)) == ["Wikipedia"])
at.text_input(key="ev_search").set_value("").run(); at.toggle(key="ev_cited_only").set_value(True).run()
cited = at.session_state.current["result"]["supporting"]; ok("F6 'only cited by verifier' shows exactly the cited items", len(cards(blob(at))) == len(cited), f"cited={cited}")
ok("F7 filtering never changes backend ranking/results", len(at.session_state.current["ranked"]) == n_all)

# ---- clear keeps history & resets filters
at.toggle(key="ev_cited_only").set_value(False).run(); at.text_input(key="ev_search").set_value("bbc").run()
at.button(key="clear_top").click().run()
ok("C1 Clear resets input/result/filters but keeps history", at.session_state.claim_input == "" and at.session_state.current is None and at.session_state.ev_search == "" and at.session_state.ev_filter == "All sources" and len(at.session_state.history) == 1)

# ---- validation & security
at = fresh({}, make_get())
for t in ["", "   "]:
    at = verify(at, t); ok(f"E1 empty input rejected ({t!r})", any("Please enter" in str(w.value) for w in at.warning) and not at.session_state.history)
at = verify(at, "not a url at all", mode="Article URL"); ok("E2 URL mode rejects non-URL input without running the pipeline", any("complete public URL" in str(w.value) for w in at.warning) and not at.session_state.history)
for u in ["http://127.0.0.1/admin", "http://169.254.169.254/latest/meta-data/", "http://localhost:8501"]:
    at = verify(at, u, mode="Article URL"); ok(f"E3 unsafe URL rejected: {u}", any("security check" in str(e.value) for e in at.error) and at.session_state.current is None)
at = fresh({}, make_get()); at = verify(at, "https://example-news.test/article", mode="Article URL")
ok("E4 valid article URL fetched, claim extracted, verified", at.session_state.current and at.session_state.current["input_type"] == "url" and "hot water" in at.session_state.current["claim"].lower())

# ---- optional keys / failures
at = fresh({}, make_get()); at = verify(at, "Drinking hot water cures COVID-19")
ok("K1 no keys -> notice shown, rule-based fallback used, no crash", any("API keys not set" in x.label for x in at.expander) and "Rule-based fallback" in at.session_state.current["engine"] and not at.exception)
at = fresh({"FACTCHECK_API_KEY": "k"}, make_get()); at = verify(at, "Drinking hot water cures COVID-19"); ok("K2 only Fact Check key -> fallback verifier", "Rule-based" in at.session_state.current["engine"])
at = fresh({"GEMINI_API_KEY": "g"}, make_get(), post=gem_post); at = verify(at, "Drinking hot water cures COVID-19"); ok("K3 only Gemini key -> Gemini verifier", "Gemini" in at.session_state.current["engine"])
at = fresh({"GEMINI_API_KEY": "bad"}, make_get(), post=gem_down); at = verify(at, "Drinking hot water cures COVID-19")
ok("K4 Gemini failure -> visible error + fallback, not hidden", any("LLM unavailable" in str(e.value) for e in at.error) and "Rule-based" in at.session_state.current["engine"])
at = fresh({}, make_get(empty=True)); at = verify(at, "Zzxq blorptastic flumbert")
ok("K5 no evidence -> warning, Unverified, no fabricated evidence", any("No relevant evidence" in str(w.value) for w in at.warning) and at.session_state.current["result"]["verdict"] == "Unverified" and at.session_state.current["ranked"] == [])
at = fresh({}, make_get(fail="news.google.com")); at = verify(at, "Drinking hot water cures COVID-19"); b = blob(at)
ok("K6 one source down -> friendly warning, other sources used", any("Google News RSS unavailable" in str(w.value) for w in at.warning) and "ENCYCLOPEDIA" in b and not at.exception)
at = fresh({}, make_get(), embed=False); at = verify(at, "Drinking hot water cures COVID-19")
ok("K7 embedding-model failure -> clear error, no fake result, no crash", any("could not be completed" in str(e.value) for e in at.error) and at.session_state.current is None and not at.exception)

# ---- History / Dashboard
at = fresh({}, make_get()); at.session_state["page"] = "Dashboard"; at.run(); b = blob(at)
ok("D1 Dashboard empty state, no fabricated numbers", "No verification data yet" in b and "Total claims verified" not in b)
at.session_state["page"] = "History"; at.run(); ok("D2 History empty state", "No claims verified yet" in blob(at))

at = fresh(BOTH, make_get(), post=gem_post); at.session_state["page"] = "Verify Claims"
for t in ["Claim number one about hot water COVID-19", "Claim number two about hot water COVID-19", "Claim number three about hot water COVID-19",
          "Claim number four about hot water COVID-19", "Claim number five about hot water COVID-19", "Claim number six about hot water COVID-19"]:
    at = verify(at, t)
hist = at.session_state.history; real = {v: sum(h["result"]["verdict"] == v for h in hist) for v in ("True", "False", "Partially True", "Unverified")}
at.session_state["page"] = "Dashboard"; at.run(); b = blob(at)
from frontend import stats
s = stats.summarize(hist)
ok("D3 dashboard counts equal counts recomputed from real history", s["counts"] == real and s["total"] == len(hist) == 6, str(real))
kp = dict(re.findall(r'<div class="k">([^<]+)</div><div class="n">(\d+)</div>', b))
ok("D4 KPI cards display those exact numbers", kp.get("Total claims verified") == "6" and all(kp.get(v) == str(n) for v, n in real.items()), str(kp))
ok("D5 donut total + recent activity + engine chart present", f'>{len(hist)}</text>' in b and "Recent verification activity" in b and "Verification engine used" in b)
ok("D6 average confidence reflects real values", abs(s["avg_conf"] - np.mean([h["result"]["confidence"] for h in hist])) < 1e-9)
at.session_state["page"] = "History"; at.run()
ok("H6 history lists every verification, newest first", len([x for x in at.button if x.key and x.key.startswith("view_")]) == 6)
at.text_input(key="hist_search").set_value("number three").run(); ok("H7 history text search", len([x for x in at.button if x.key and x.key.startswith("view_")]) == 1)
at.text_input(key="hist_search").set_value("").run(); at.multiselect(key="hist_filter").set_value(["False"]).run()
ok("H8 history verdict filter", len([x for x in at.button if x.key and x.key.startswith("view_")]) == real["False"], f"False={real['False']}")
at.multiselect(key="hist_filter").set_value([]).run(); idx = [x.key for x in at.button if x.key and x.key.startswith("view_")][0]
at.button(key=idx).click().run(); ok("H9 'View result' reopens the saved result on Verify page without re-running", at.session_state.page == "Verify Claims" and at.session_state.current is hist[int(idx.split('_')[1])] and len(at.session_state.history) == 6)
at.session_state["page"] = "History"; at.run(); at.button(key="del_0").click().run(); ok("H10 delete single entry", len(at.session_state.history) == 5)
at.button(key="hist_clear").click().run(); ok("H11 Clear history asks for confirmation first", len(at.session_state.history) == 5 and at.session_state.confirm_clear)
at.button(key="hist_cancel").click().run(); ok("H12 cancel keeps history", len(at.session_state.history) == 5 and not at.session_state.confirm_clear)
at.button(key="hist_clear").click().run(); at.button(key="hist_confirm").click().run(); ok("H13 confirmed Clear history empties it", at.session_state.history == [])

# ---- report / copy text
from frontend.report import build_report
from frontend.components import summary_text
at = fresh(BOTH, make_get(), post=gem_post); at = verify(at, "Drinking hot water cures COVID-19"); e = at.session_state.current
rep = build_report(e); ok("R1 report has project name, claim, verdict, confidence, explanation, conflicts, links, timestamp",
   all(s in rep for s in ["Multi-Source Fact Verification Framework", "Drinking hot water cures COVID-19", f"Verdict    : {e['result']['verdict']}", f"Confidence : {e['result']['confidence']}%", "Evidence [1]", "CONFLICTING", "https://www.politifact.com/x", e["timestamp"]]))
t = summary_text(e); ok("R2 copy text = verdict + explanation", f"Verdict: {e['result']['verdict']}" in t and "Explanation:" in t)
print("\nFAILURES:", FAIL); sys.exit(1 if FAIL else 0)
