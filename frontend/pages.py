"""Page renderers: Home, Verify Claims, Dashboard, History, About Project.
Pages only call backend functions (run_pipeline) and display their real output / the real session history."""
import re

import requests
import streamlit as st

from backend.config import FACTCHECK_KEY, GEMINI_KEY, MAX_INPUT_CHARS, redact
from backend.verification import run_pipeline
from . import stats
from .components import (STAGES, activity_list, claim_card, copy_button, donut, empty_state, esc, evidence_card, feature_cards,
                         info_card, kpi, md, now_str, page_header, section, source_analysis, summary_text, tech_chips,
                         verdict_card, verdict_pill, workflow_html)
from .icons import hero_uri, icon
from .report import build_report
from .samples import SAMPLES
from .styles import VERDICT_STYLE

HOME, VERIFY, DASH, HIST, ABOUT = "Home", "Verify Claims", "Dashboard", "History", "About Project"
HISTORY_LIMIT = 50
FILTERS = {"All sources": None, "Fact-check": "Fact-check", "News": "News", "Encyclopedia": "Encyclopedia"}
MODES = {"Claim / Headline": ("Type or paste a claim or news headline…", 110),
         "Article text": ("Paste the article text. The verifier extracts the main claim from it…", 230),
         "Article URL": ("https://example.com/news/article  (public http/https pages only)", 80)}
PICK = "Choose a sample claim…"


# ---------------------------------------------------------------- callbacks
def goto(page: str):
    st.session_state.page = page


def _clear_current():
    """Reset input + current result. History is intentionally untouched."""
    st.session_state.claim_input = ""
    st.session_state.current = None
    st.session_state.sample_pick = PICK
    st.session_state.ev_filter = "All sources"
    st.session_state.ev_search = ""
    st.session_state.ev_cited_only = False


def _apply_sample():
    pick = st.session_state.sample_pick
    for title, text in SAMPLES:
        if title == pick:
            st.session_state.claim_input = text
            st.session_state.input_mode = "Claim / Headline"


def _view_history(idx: int):
    st.session_state.current = st.session_state.history[idx]
    st.session_state.page = VERIFY


def _delete_history(idx: int):
    cur = st.session_state.current
    if cur is not None and cur is st.session_state.history[idx]:
        st.session_state.current = None
    del st.session_state.history[idx]


def _ask_clear_history():
    st.session_state.confirm_clear = True


def _cancel_clear_history():
    st.session_state.confirm_clear = False


def _clear_history():
    st.session_state.history = []
    st.session_state.confirm_clear = False


# ---------------------------------------------------------------- HOME
def home_page():
    with st.container(key="hero"):
        left, right = st.columns([1.15, 1], vertical_alignment="center", gap="large")
        with left:
            md(f'<span class="eyebrow">{icon("shield", 16, "#cfe0ff")} Evidence-based fact verification</span>'
               '<div class="hero-title">Verify claims with <span>evidence, not opinion.</span></div>'
               '<div class="hero-sub">Multi-Source Fact Verification Framework: an AI-assisted checker that retrieves live fact-checks, news and '
               'encyclopedia sources, ranks them semantically and weighs them by source credibility, using Retrieval-Augmented Generation.</div>'
               '<div class="chips-hero"><span>3 live evidence sources</span><span>FAISS semantic ranking</span><span>4 verdict categories</span></div>')
            st.write("")
            b1, b2, _ = st.columns([1.2, 1.2, 1])
            b1.button("Start verifying  →", type="primary", on_click=goto, args=(VERIFY,), width="stretch", key="hero_cta")
            b2.button("About the project", on_click=goto, args=(ABOUT,), width="stretch", key="hero_about")
        with right:
            md(f'<img class="hero-img" alt="Fact verification illustration" src="{hero_uri()}"/>')

    section("Project objectives", "What the framework is designed to achieve.")
    feature_cards([
        ("target", "Evidence-based verdicts", "Every verdict is grounded in documents retrieved from independent sources, not in the model's memory."),
        ("eye", "Transparent reasoning", "Each result shows the explanation, conflicting information, and every evidence item with its credibility and similarity."),
        ("lock", "Resilient and secure", "Optional API keys, graceful fallbacks when a source or model fails, and SSRF-safe URL handling."),
    ])
    section("Key features")
    feature_cards([
        ("database", "Multi-source retrieval", "Google Fact Check Tools API, Google News RSS and the Wikipedia API are queried in parallel."),
        ("bars", "Semantic ranking", "Sentence-Transformer embeddings and FAISS similarity search keep only evidence relevant to the claim."),
        ("scale", "Credibility weighting", "A trusted-source registry weights each item, so a fact-checker counts for more than an unknown blog."),
        ("sparkles", "Gemini RAG + fallback", "Gemini judges the claim against the evidence; a rule-based verifier takes over if Gemini is unavailable."),
        ("hash", "Evidence integrity", "Each retrieved item carries a SHA-256 fingerprint so results can be audited and compared."),
        ("link", "Article URL support", "Paste a public article link: the page is fetched securely and its main claim is extracted and verified."),
    ])
    section("How it works", "Five stages from input to verdict.")
    md(workflow_html())
    section("Technologies used")
    tech_chips([("code", "Python", "Core language"), ("layers", "Streamlit", "Frontend"), ("globe", "Requests", "HTTP / APIs"),
                ("file", "BeautifulSoup", "Article extraction"), ("cpu", "NumPy", "Numerical processing"),
                ("sparkles", "Sentence Transformers", "all-MiniLM-L6-v2 embeddings"), ("search", "FAISS", "Semantic search"),
                ("sparkles", "Google Gemini API", "RAG verification"), ("shield", "Fact Check Tools API", "Fact-check retrieval"),
                ("news", "Google News RSS", "News retrieval"), ("book", "Wikipedia API", "Background information")])
    st.write("")
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    with c1:
        md('<div class="card"><h4>Ready to check a claim?</h4><p>Open the verification workspace, paste a claim, headline, article or URL, '
           'and see the evidence behind the verdict.</p></div>')
    c2.button("Open Verify Claims  →", type="primary", on_click=goto, args=(VERIFY,), width="stretch", key="home_cta2")


# ---------------------------------------------------------------- VERIFY
def _missing_key_notice():
    msgs = []
    if not FACTCHECK_KEY:
        msgs.append("**FACTCHECK_API_KEY** not set: Google Fact Check results are skipped (news + Wikipedia still used).")
    if not GEMINI_KEY:
        msgs.append("**GEMINI_API_KEY** not set: the rule-based fallback verifier is used instead of Gemini "
                    "(it is conservative: numeric claims backed only by news headlines usually stay Unverified).")
    if msgs:
        with st.expander("Optional API keys not set. The app still works with fallbacks.", icon=":material/info:"):
            st.markdown("\n".join("- " + m for m in msgs))


def _friendly(detail: str) -> str:
    d = detail.lower()
    if any(k in d for k in ("nameresolution", "failed to resolve", "max retries", "connection", "unreachable")):
        return "could not connect (check your internet connection / firewall)."
    if "timed out" in d or "timeout" in d:
        return "the request timed out."
    if "http 4" in d or "http 5" in d:
        return "the service returned an error (" + redact(detail)[:120] + ")."
    return "the source returned unusable data."


def _source_warnings(errors):
    for e in errors:
        name, _, detail = e.partition(": ")
        st.warning(f"{name} unavailable: {_friendly(detail)} Other sources were still used.", icon=":material/warning:")
    if errors:
        with st.expander("Technical details of source errors"):
            for e in errors:
                st.code(redact(e), language=None)


def _run_and_store(text: str, tracker):
    """Runs the backend pipeline while animating the 5-stage tracker from the real progress callbacks."""
    def paint(done, active, err=False, note=""):
        states = ["done" if i < done else ("active" if i == active else "") for i in range(len(STAGES))]
        if err and 0 <= active < len(states):
            states[active] = "err"
        tracker.markdown(workflow_html(states) + (f'<div class="body-text" style="margin:10px 4px 0">{esc(note)}</div>' if note else ""),
                         unsafe_allow_html=True)

    stage = {"active": 0}
    paint(0, 0, note="Starting verification…")

    def progress(msg):
        m = re.match(r"^(\d)\.", msg)
        n = int(m.group(1)) if m else None
        if n == 1:
            stage["active"] = 1; paint(1, 1, note=msg)
        elif n == 2:
            stage["active"] = 1; paint(1, 1, note=msg)
        elif n == 3:
            stage["active"] = 2; paint(2, 2, note=msg)
        elif n == 4:
            stage["active"] = 3; paint(3, 3, note=msg)
        elif n == 5:
            paint(5, -1, note=msg)
        else:
            paint(1 if stage["active"] else 0, stage["active"], note=msg)

    try:
        entry = run_pipeline(text, progress)
    except ValueError as e:  # rejected URL / empty or oversized input / unreadable page
        paint(0, stage["active"], err=True, note="Input rejected")
        st.error(f"{redact(e)}", icon=":material/lock:")
        return
    except requests.exceptions.RequestException as e:
        paint(0, stage["active"], err=True, note="Network error")
        st.error(f"Network error while fetching the page: {redact(e)}", icon=":material/wifi_off:")
        return
    except Exception as e:  # e.g. embedding-model download/loading failure: never fake a result
        paint(0, stage["active"], err=True, note="Verification failed")
        st.error(f"Verification could not be completed: {type(e).__name__}: {redact(e)}")
        if isinstance(e, (ImportError, OSError)):
            st.info("This usually means the embedding model (all-MiniLM-L6-v2) could not be loaded. "
                    "Check `pip install -r requirements.txt` and your internet connection (first run downloads the model).")
        return
    tracker.empty()      # results below replace the loading animation
    entry["timestamp"] = now_str()
    st.session_state.current = entry
    st.session_state.history.append(entry)
    del st.session_state.history[:-HISTORY_LIMIT]     # keep memory bounded


def _results(entry: dict):
    r = entry["result"]
    ranked = entry["ranked"]
    md(f"<div class='lbl' style='margin-top:18px'>Verified on {esc(entry['timestamp'])} · Engine: {esc(entry['engine'])}</div>")
    _source_warnings(entry.get("source_errors", []))
    if entry.get("llm_error"):
        st.error(redact(entry["llm_error"]), icon=":material/error:")
    if not ranked:
        st.warning("No relevant evidence was found for this claim (nothing passed the similarity threshold). "
                   "The verdict below reflects that.", icon=":material/search_off:")

    verdict_card(r)
    st.write("")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        claim_card("Original claim", entry["claim"])
        info_card("Conflicting information", str(r.get("conflicts", "None")), "alert")
    with c2:
        info_card("Verification explanation", str(r.get("reasoning", "")), "sparkles")
        md(f'<div class="card" style="margin-bottom:14px"><div class="lbl">Pipeline summary</div><div class="meta">'
           f'<span class="chip">Retrieved <b>{entry["retrieved_count"]}</b></span><span class="chip">Passed threshold <b>{len(ranked)}</b></span>'
           f'<span class="chip">Input: <b>{esc(entry["input_type"])}</b></span></div></div>')

    b1, b2, b3, _b4 = st.columns([1, 1, 1, 1])
    with b1:
        copy_button(summary_text(entry))
    with b2:
        st.download_button("Download report (.txt)", build_report(entry), file_name="verification_report.txt", mime="text/plain",
                           width="stretch", key=f"dl_{entry['timestamp']}", icon=":material/download:")
    with b3:
        st.button("Clear result", on_click=_clear_current, width="stretch", icon=":material/delete_sweep:")

    if ranked:
        section("Source analysis", "Charts use the real credibility and similarity values returned by the backend.")
        source_analysis(ranked)

    section("Evidence", "Source-wise evidence behind the verdict. Filtering only changes what is displayed, not the backend ranking.")
    f1, f2, f3 = st.columns([2.2, 1.3, 1.5])
    with f1:
        choice = st.radio("Source type", list(FILTERS), horizontal=True, key="ev_filter", label_visibility="collapsed")
    with f2:
        cited_only = st.toggle("Only evidence cited by the verifier", key="ev_cited_only")
    with f3:
        q = st.text_input("Search evidence", key="ev_search", placeholder="Filter by publisher or title",
                          label_visibility="collapsed").strip().lower()
    cited = set()
    for x in r.get("supporting") or []:
        try:
            cited.add(int(x))
        except (TypeError, ValueError):
            pass
    shown = 0
    for i, e in enumerate(ranked, 1):  # display-only filter; ranking untouched, original numbering kept
        if FILTERS[choice] and e["type"] != FILTERS[choice]:
            continue
        if cited_only and i not in cited:
            continue
        if q and q not in (e.get("publisher") or "").lower() and q not in (e.get("title") or "").lower():
            continue
        evidence_card(i, e, i in cited)
        shown += 1
    if ranked:
        st.caption(f"Showing {shown} of {len(ranked)} ranked evidence items · {len(cited)} cited by the verifier.")
        if shown == 0:
            st.info("No evidence matches the current filter.")


def verify_page():
    page_header("search", "Verify Claims", "Check a claim, headline, article or URL against live, credibility-weighted evidence.")
    _missing_key_notice()
    with st.container(key="inputcard"):
        md('<div class="lbl">Input type</div>')
        mode = st.radio("Input type", list(MODES), horizontal=True, key="input_mode", label_visibility="collapsed")
        placeholder, height = MODES[mode]
        st.selectbox("Sample claims", [PICK] + [t for t, _ in SAMPLES], key="sample_pick", on_change=_apply_sample,
                     help="Fills the box with sample input text only. The verdict always comes from the live pipeline.")
        st.text_area("input", key="claim_input", height=height, label_visibility="collapsed", max_chars=MAX_INPUT_CHARS, placeholder=placeholder)
        c1, c2, _ = st.columns([1.3, 1, 3])
        verify_clicked = c1.button("Verify Claim", type="primary", width="stretch", key="verify_btn", icon=":material/verified:")
        c2.button("Clear", on_click=_clear_current, width="stretch", key="clear_top", icon=":material/backspace:")

    tracker = st.empty()
    if verify_clicked:
        text = st.session_state.claim_input.strip()
        if not text:
            st.warning("Please enter a claim, headline, article text, or URL before verifying.", icon=":material/edit:")
        elif mode == "Article URL" and not re.match(r"^https?://\S+$", text):
            st.warning("Please enter one complete public URL starting with http:// or https:// (no spaces).", icon=":material/link_off:")
        else:
            _run_and_store(text, tracker)

    entry = st.session_state.current
    if entry:
        _results(entry)
    elif not verify_clicked:
        tracker.markdown(workflow_html(), unsafe_allow_html=True)   # idle preview lives in the SAME placeholder the loader uses


# ---------------------------------------------------------------- DASHBOARD
def dashboard_page():
    page_header("dashboard", "Dashboard", "Live statistics computed from the verifications you ran in this session.")
    hist = st.session_state.history
    if not hist:
        empty_state("dashboard", "No verification data yet",
                    "Verify a claim and this dashboard fills with real statistics. Nothing here is sample data.")
        st.button("Go to Verify Claims  →", type="primary", on_click=goto, args=(VERIFY,), key="dash_empty_cta")
        return
    s = stats.summarize(hist)
    c = s["counts"]
    cards = [kpi("Total claims verified", s["total"], f"avg. confidence {s['avg_conf']:.0f}%", "#2563eb")]
    for v in stats.VERDICTS:
        cards.append(kpi(v, c[v], f"{s['pct'][v]:.0f}% of claims", VERDICT_STYLE[v]["color"]))
    md('<div class="grid g5" style="margin-bottom:16px">' + "".join(cards) + "</div>")

    from .components import bar_chart
    a, b = st.columns([1.1, 1], gap="medium")
    with a:
        donut(c, s["total"])
    with b:
        rows = [(v, s["avg_conf_by_verdict"][v]) for v in stats.VERDICTS if s["avg_conf_by_verdict"][v] is not None]
        bar_chart("Average confidence by verdict", rows, max_val=100, fmt="{:.0f}%", default_color="#2563eb")
        if s["sources"]:
            bar_chart("Evidence used, by source type", list(s["sources"].items()), max_val=max(s["sources"].values()), fmt="{:.0f}", default_color="#7c5cff")
    d1, d2, d3 = st.columns(3, gap="medium")
    with d1:
        bar_chart("Verification engine used", list(s["engines"].items()), max_val=max(s["engines"].values()), fmt="{:.0f}", default_color="#00796b")
    with d2:
        md(kpi("Evidence retrieved", s["evidence_retrieved"], "across all claims", "#0a2a66"))
    with d3:
        md(kpi("Passed threshold", s["evidence_ranked"], "ranked evidence items", "#00796b"))
    activity_list([h for _, h in stats.filter_history(hist)[:8]])


# ---------------------------------------------------------------- HISTORY
def history_page():
    page_header("history", "History", "Claims verified in this browser session. Reopen any result without re-running the pipeline.")
    hist = st.session_state.history
    if not hist:
        empty_state("history", "No claims verified yet in this session", "Results appear here after you verify a claim.")
        st.button("Go to Verify Claims  →", type="primary", on_click=goto, args=(VERIFY,), key="hist_empty_cta")
        return
    f1, f2, f3 = st.columns([2, 2, 1.2], vertical_alignment="bottom")
    with f1:
        q = st.text_input("Search claims", key="hist_search", placeholder="Search claim text")
    with f2:
        vf = st.multiselect("Verdict", list(stats.VERDICTS), key="hist_filter", placeholder="All verdicts")
    with f3:
        st.download_button("Export CSV", stats.history_csv(hist), file_name="verification_history.csv", mime="text/csv",
                           width="stretch", icon=":material/download:", key="hist_csv")
    if st.session_state.confirm_clear:
        st.warning(f"Delete all {len(hist)} history entries? This cannot be undone.", icon=":material/warning:")
        k1, k2, _ = st.columns([1, 1, 3])
        k1.button("Yes, clear history", type="primary", on_click=_clear_history, width="stretch", key="hist_confirm")
        k2.button("Cancel", on_click=_cancel_clear_history, width="stretch", key="hist_cancel")
    else:
        st.button("Clear history", on_click=_ask_clear_history, icon=":material/delete:", key="hist_clear")
    rows = stats.filter_history(hist, q, vf)
    st.caption(f"{len(rows)} of {len(hist)} entries")
    if not rows:
        st.info("No history entries match your search or filter.")
    for idx, h in rows:
        v = h["result"].get("verdict", "Unverified")
        a, b, c = st.columns([5.2, 1.2, 1.2], vertical_alignment="center")
        a.markdown(f"""<div class="card" style="margin-bottom:6px"><div class="claim-text">{esc(h['claim'][:220])}</div>
          <div class="meta" style="margin-top:10px">{verdict_pill(v)}<span class="chip">Confidence {esc(h['result'].get('confidence',0))}%</span>
          <span class="chip">🕒 {esc(h['timestamp'])}</span><span class="chip">{esc(len(h['ranked']))} evidence items</span></div></div>""",
                   unsafe_allow_html=True)
        b.button("View result", key=f"view_{idx}", on_click=_view_history, args=(idx,), width="stretch")
        c.button("Delete", key=f"del_{idx}", on_click=_delete_history, args=(idx,), width="stretch", icon=":material/delete:")


# ---------------------------------------------------------------- ABOUT
def about_page():
    page_header("info", "About Project", "Multi-Source Fact Verification Framework: an evidence-based approach using Retrieval-Augmented Generation.")
    section("Objectives")
    feature_cards([("target", "Verify with evidence", "Check claims, headlines, articles and URLs against multiple independent sources."),
                   ("eye", "Explain every verdict", "Show the explanation, conflicts and each source's credibility and similarity."),
                   ("lock", "Stay robust", "Keep working when a source, API key or model is unavailable.")])
    section("Methodology", "The pipeline preserved from the original implementation.")
    md(workflow_html())
    md("""<div class="grid g2" style="margin-top:16px">
<div class="card"><h4>1 · Acquisition and claim extraction</h4><p>URLs are validated (public hosts only, redirects re-checked), the article is downloaded with size limits, and one main claim is extracted from the text.</p></div>
<div class="card"><h4>2 · Retrieval</h4><p>Google Fact Check Tools (optional key), Google News RSS and Wikipedia are queried in parallel; each item gets a SHA-256 fingerprint and a credibility score from a trusted-source registry.</p></div>
<div class="card"><h4>3 · Ranking</h4><p>Claim and evidence are embedded with all-MiniLM-L6-v2 and ranked with FAISS inner-product search; items below the similarity threshold are discarded; weight = similarity × credibility.</p></div>
<div class="card"><h4>4 · Verification</h4><p>Gemini judges the claim using only the retrieved evidence and a fixed rubric; its JSON is validated. If Gemini is unavailable, a rule-based verifier produces the verdict.</p></div></div>""")
    section("Architecture")
    md("""<div class="arch">
<div class="layer"><span class="tag">FRONTEND</span><span><b>Streamlit</b>: <code>frontend/</code> (ui, pages, components, styles, stats, report). Displays backend results and session history only.</span></div>
<div class="layer"><span class="tag b">BACKEND</span><span><code>backend/</code>: verification, retrieval, embeddings (FAISS), credibility, security, article_extractor, config.</span></div>
<div class="layer"><span class="tag g">EXTERNAL</span><span>Google Fact Check Tools API · Google News RSS · Wikipedia API · Google Gemini API (all HTTPS).</span></div></div>""")
    section("Technologies")
    tech_chips([("code", "Python", "Core language"), ("layers", "Streamlit", "Frontend"), ("globe", "Requests", "HTTP / APIs"),
                ("file", "BeautifulSoup", "Article extraction"), ("cpu", "NumPy", "Numerics"), ("sparkles", "Sentence Transformers", "Embeddings"),
                ("search", "FAISS", "Vector search"), ("sparkles", "Gemini API", "RAG verification"), ("shield", "Fact Check Tools", "Fact-checks"),
                ("news", "Google News RSS", "News"), ("book", "Wikipedia API", "Background")])
    section("Limitations")
    md("""<div class="card"><p>History and dashboard statistics live in the browser session and reset when the page is reloaded (export the CSV from History to keep them).
Google News supplies headlines only. The conflicting-information text comes from the verifier; individual evidence items are not labelled as conflicting by the backend.
Verdict quality depends on the sources reachable at the time of the check.</p></div>""")
