"""UI shell: page config, session state, sidebar navigation and page routing."""
import os

import streamlit as st
from PIL import Image

from backend.config import FACTCHECK_KEY, GEMINI_KEY
from . import pages
from .icons import ASSETS, icon, logo_uri
from .pages import ABOUT, DASH, HIST, HOME, PICK, VERIFY
from .styles import inject_css

NAV = [(HOME, ":material/home:"), (VERIFY, ":material/fact_check:"), (DASH, ":material/dashboard:"),
       (HIST, ":material/history:"), (ABOUT, ":material/info:")]


def _init_state():
    ss = st.session_state
    ss.setdefault("page", HOME)
    ss.setdefault("input_mode", "Claim / Headline")
    ss.setdefault("claim_input", "")
    ss.setdefault("sample_pick", PICK)
    ss.setdefault("current", None)        # currently displayed verification entry
    ss.setdefault("history", [])          # session-only history (no database)
    ss.setdefault("confirm_clear", False)
    ss.setdefault("ev_filter", "All sources")
    ss.setdefault("ev_search", "")
    ss.setdefault("ev_cited_only", False)


def _sidebar():
    with st.sidebar:
        st.markdown(f'<div class="brand"><img alt="logo" src="{logo_uri()}"/><div><div class="t">Fact Verification<br>Framework</div>'
                    f'<div class="s">RAG · Multi-source</div></div></div>', unsafe_allow_html=True)
        st.markdown('<div class="side-h">Navigation</div>', unsafe_allow_html=True)
        for name, ic in NAV:
            st.button(name, key=f"nav_{name}", icon=ic, on_click=pages.goto, args=(name,), width="stretch",
                      type="primary" if st.session_state.page == name else "secondary")
        st.markdown('<div class="side-h">System status</div>', unsafe_allow_html=True)

        def row(label, ok, off):
            st.markdown(f'<div class="status-row"><span>{label}</span><span><span class="dot {"ok" if ok else "warn"}"></span>{"Active" if ok else off}</span></div>',
                        unsafe_allow_html=True)
        row("Fact-check API", bool(FACTCHECK_KEY), "No key")
        row("Gemini LLM", bool(GEMINI_KEY), "Fallback")
        st.markdown('<div class="status-row"><span>Embeddings</span><span>MiniLM + FAISS</span></div>', unsafe_allow_html=True)
        return st.empty()


def run():
    fav = Image.open(os.path.join(ASSETS, "favicon.png"))
    st.set_page_config(page_title="Fact Verification Framework", page_icon=fav, layout="wide", initial_sidebar_state="auto")
    inject_css()
    _init_state()
    note = _sidebar()
    {HOME: pages.home_page, VERIFY: pages.verify_page, DASH: pages.dashboard_page,
     HIST: pages.history_page, ABOUT: pages.about_page}[st.session_state.page]()
    n = len(st.session_state.history)     # filled after the page ran, so it is always current
    note.markdown(f'<div class="side-note">{n} verification(s) in this session.<br>History is kept in the browser session only.</div>', unsafe_allow_html=True)
