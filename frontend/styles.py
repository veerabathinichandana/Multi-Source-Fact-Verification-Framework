"""Design system: navy / white premium SaaS look, rounded cards, soft shadows, subtle animation, responsive grids."""
import streamlit as st

NAVY, BLUE, INK = "#0a2a66", "#2563eb", "#0f1d3a"

VERDICT_STYLE = {
    "True": {"color": "#188038", "bg": "#e6f4ea", "grad": "linear-gradient(135deg,#188038,#34a853)", "icon": "check", "tag": "Supported by evidence"},
    "False": {"color": "#d93025", "bg": "#fce8e6", "grad": "linear-gradient(135deg,#c5221f,#ea4335)", "icon": "x", "tag": "Contradicted by evidence"},
    "Partially True": {"color": "#e37400", "bg": "#fef3e0", "grad": "linear-gradient(135deg,#e37400,#f9ab00)", "icon": "alert", "tag": "Partly supported"},
    "Unverified": {"color": "#5f6368", "bg": "#eceff1", "grad": "linear-gradient(135deg,#5f6368,#80868b)", "icon": "help", "tag": "Not enough evidence"},
}
TYPE_STYLE = {
    "Fact-check": {"color": "#7b1fa2", "bg": "#f3e5f5", "label": "FACT-CHECK", "icon": "shield"},
    "News": {"color": "#1a73e8", "bg": "#e8f0fe", "label": "NEWS", "icon": "news"},
    "Encyclopedia": {"color": "#00796b", "bg": "#e0f2f1", "label": "ENCYCLOPEDIA", "icon": "book"},
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --navy:#0a2a66; --navy2:#0b1f4d; --blue:#2563eb; --ink:#0f1d3a; --muted:#5b6b8c; --line:#e2e8f4; --bg:#f4f7fc; }
html, body, [class*="css"], .stApp { font-family:'Inter','Segoe UI',Roboto,Arial,sans-serif; color:var(--ink); }
.stApp { background: radial-gradient(1200px 500px at 85% -10%, #dfe9ff 0%, rgba(244,247,252,0) 60%), var(--bg); }
#MainMenu, footer, header[data-testid="stHeader"] { visibility:hidden; height:0; }
.block-container { padding-top:1.6rem; padding-bottom:3rem; max-width:1200px; }
h1,h2,h3,h4 { color:var(--ink); letter-spacing:-.015em; }
.ic { vertical-align:middle; }
@keyframes fadeUp { from {opacity:0; transform:translateY(8px);} to {opacity:1; transform:none;} }
@keyframes pulse { 0%{box-shadow:0 0 0 0 rgba(37,99,235,.55);} 70%{box-shadow:0 0 0 12px rgba(37,99,235,0);} 100%{box-shadow:0 0 0 0 rgba(37,99,235,0);} }
@keyframes spin { to { transform:rotate(360deg);} }
@keyframes shimmer { 0%{background-position:-200px 0;} 100%{background-position:200px 0;} }
@keyframes grow { from { width:0; } }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#0b1f4d 0%,#0a2a66 100%); border-right:none; }
section[data-testid="stSidebar"] * { color:#dbe6ff; }
section[data-testid="stSidebar"] .block-container { padding-top:1.2rem; }
.brand { display:flex; align-items:center; gap:12px; margin:4px 0 18px; }
.brand img { width:44px; height:44px; border-radius:12px; box-shadow:0 6px 16px rgba(0,0,0,.35); }
.brand .t { font-weight:800; color:#fff !important; font-size:1.02rem; line-height:1.15; }
.brand .s { font-size:.7rem; color:#8fb0f5 !important; letter-spacing:.08em; text-transform:uppercase; margin-top:2px; }
.side-h { font-size:.68rem; letter-spacing:.12em; color:#7f9fe0 !important; font-weight:700; margin:20px 0 8px; text-transform:uppercase; }
section[data-testid="stSidebar"] .stButton > button { width:100%; justify-content:flex-start; background:transparent; border:1px solid transparent;
    color:#cfdcff !important; font-weight:600; border-radius:12px; padding:.62rem .9rem; transition:all .15s; box-shadow:none; }
section[data-testid="stSidebar"] .stButton > button * { color:#cfdcff !important; text-align:left; }
section[data-testid="stSidebar"] .stButton > button > div { justify-content:flex-start !important; width:100%; }
section[data-testid="stSidebar"] .stButton > button:hover { background:rgba(255,255,255,.08); border-color:rgba(255,255,255,.12); }
section[data-testid="stSidebar"] .stButton > button[kind="primary"], section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
    background:rgba(255,255,255,.14) !important; border:1px solid rgba(255,255,255,.22) !important; box-shadow:inset 3px 0 0 #6aa3ff !important; }
section[data-testid="stSidebar"] .stButton > button[kind="primary"] *, section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] * { color:#fff !important; }
.status-row { display:flex; justify-content:space-between; align-items:center; font-size:.82rem; padding:8px 11px; background:rgba(255,255,255,.07);
    border:1px solid rgba(255,255,255,.1); border-radius:10px; margin-bottom:6px; }
.dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; }
.dot.ok { background:#34d27b; box-shadow:0 0 8px #34d27b; } .dot.warn { background:#fbbf24; }
.side-note { font-size:.74rem; color:#8fb0f5 !important; line-height:1.5; margin-top:14px; }

/* ---------- Hero ---------- */
.st-key-hero { background:linear-gradient(135deg,#071a45 0%,#0a2a66 45%,#2563eb 130%); border-radius:26px; padding:34px 36px; position:relative; overflow:hidden;
    box-shadow:0 22px 50px rgba(10,42,102,.28); animation:fadeUp .5s ease both; }
.st-key-hero::after { content:""; position:absolute; right:-80px; top:-80px; width:320px; height:320px; border-radius:50%; background:radial-gradient(circle,rgba(127,176,255,.35),rgba(127,176,255,0) 70%); pointer-events:none; }
.st-key-hero * { color:#fff; }
.eyebrow { display:inline-flex; align-items:center; gap:8px; font-size:.74rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase;
    background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.25); padding:6px 12px; border-radius:999px; color:#cfe0ff !important; }
.hero-title { font-size:2.5rem; line-height:1.1; font-weight:800; margin:16px 0 12px; letter-spacing:-.025em; color:#fff !important; }
.hero-title span { background:linear-gradient(90deg,#9cc4ff,#ffffff); -webkit-background-clip:text; background-clip:text; color:transparent !important; }
.hero-sub { font-size:1.04rem; line-height:1.65; color:#cfdcf7 !important; max-width:560px; }
.hero-img { width:100%; max-width:520px; animation:fadeUp .8s ease both; filter:drop-shadow(0 18px 30px rgba(0,0,0,.25)); }
.st-key-hero .stButton > button { border-radius:14px; padding:.75rem 1.4rem; font-weight:700; }
.st-key-hero .stButton > button[kind="secondary"], .st-key-hero .stButton > button[data-testid="stBaseButton-secondary"] { background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.35); }
.st-key-hero .stButton > button[kind="secondary"] *, .st-key-hero .stButton > button[data-testid="stBaseButton-secondary"] * { color:#fff !important; }
.st-key-hero .stButton > button[kind="primary"], .st-key-hero .stButton > button[data-testid="stBaseButton-primary"] { background:#fff !important; border:none !important; box-shadow:0 10px 24px rgba(0,0,0,.25) !important; }
.st-key-hero .stButton > button[kind="primary"] *, .st-key-hero .stButton > button[data-testid="stBaseButton-primary"] * { color:#0a2a66 !important; }
.chips-hero { display:flex; gap:10px; flex-wrap:wrap; margin-top:18px; }
.chips-hero span { font-size:.8rem; background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.2); padding:6px 12px; border-radius:999px; color:#e5eeff !important; }

/* ---------- Sections / cards ---------- */
.sec-h { margin:34px 0 6px; font-size:1.55rem; font-weight:800; letter-spacing:-.02em; }
.sec-s { color:var(--muted); font-size:.98rem; margin-bottom:18px; max-width:720px; line-height:1.6; }
.page-h { display:flex; align-items:center; gap:14px; margin:6px 0 4px; }
.page-h .badge-ic { width:46px; height:46px; border-radius:14px; background:linear-gradient(135deg,#0a2a66,#2563eb); display:flex; align-items:center; justify-content:center; box-shadow:0 8px 18px rgba(37,99,235,.3); }
.page-h h1 { margin:0; font-size:1.75rem; font-weight:800; }
.page-sub { color:var(--muted); margin:2px 0 18px 60px; font-size:.95rem; }
.grid { display:grid; gap:16px; }
.g3 { grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); }
.g4 { grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); }
.g5 { grid-template-columns:repeat(auto-fit,minmax(168px,1fr)); }
.g2 { grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); }
.card { background:#fff; border:1px solid var(--line); border-radius:18px; padding:20px 22px; box-shadow:0 2px 10px rgba(15,29,58,.05); animation:fadeUp .45s ease both; }
.card.hover:hover { transform:translateY(-3px); box-shadow:0 14px 30px rgba(15,29,58,.1); transition:all .2s; }
.card h4 { margin:0 0 8px; font-size:1.02rem; font-weight:700; }
.card p, .body-text { color:#3c4a68; font-size:.94rem; line-height:1.6; margin:0; }
.ic-box { width:44px; height:44px; border-radius:13px; display:flex; align-items:center; justify-content:center; margin-bottom:12px; background:#e8f0ff; }
.lbl { font-size:.7rem; letter-spacing:.09em; text-transform:uppercase; color:#7a89a8; font-weight:700; margin-bottom:6px; }
.claim-text { font-size:1.06rem; color:var(--ink); line-height:1.55; font-weight:500; }

/* workflow */
.flow { display:grid; grid-template-columns:repeat(5,1fr); gap:10px; align-items:stretch; }
.flow .step { position:relative; background:#fff; border:1px solid var(--line); border-radius:18px; padding:18px 14px; text-align:center; box-shadow:0 2px 10px rgba(15,29,58,.05); animation:fadeUp .5s ease both; }
.flow .step .n { position:absolute; top:-11px; left:50%; transform:translateX(-50%); background:var(--navy); color:#fff; font-size:.7rem; font-weight:700; width:22px; height:22px; border-radius:50%; display:flex; align-items:center; justify-content:center; }
.flow .step .ic-box { margin:6px auto 10px; }
.flow .step b { display:block; font-size:.95rem; margin-bottom:4px; }
.flow .step span { font-size:.78rem; color:var(--muted); line-height:1.4; display:block; }
.flow .step:not(:last-child)::after { content:""; position:absolute; right:-11px; top:50%; width:12px; height:12px; border-top:2px solid #9db6ee; border-right:2px solid #9db6ee; transform:translateY(-50%) rotate(45deg); }
.flow .step.done { border-color:#34a853; background:#f3fbf5; } .flow .step.done .n { background:#188038; }
.flow .step.active { border-color:var(--blue); background:#f1f6ff; animation:pulse 1.4s infinite; } .flow .step.active .n { background:var(--blue); }
.flow .step.active .ic-box img { animation:spin 1.6s linear infinite; }
.flow .step.err { border-color:#d93025; background:#fff5f4; }
@media (max-width:900px) { .flow { grid-template-columns:1fr; } .flow .step:not(:last-child)::after { display:none; } .hero-title { font-size:1.8rem; } }

/* tech chips */
.techs { display:flex; flex-wrap:wrap; gap:10px; }
.tech { display:flex; align-items:center; gap:9px; background:#fff; border:1px solid var(--line); border-radius:14px; padding:10px 14px; font-weight:600; font-size:.88rem; box-shadow:0 1px 6px rgba(15,29,58,.04); }
.tech small { color:var(--muted); font-weight:500; display:block; font-size:.72rem; }

/* ---------- Verify ---------- */
.st-key-inputcard { background:#fff; border:1px solid var(--line); border-radius:20px; padding:20px 22px 12px; box-shadow:0 6px 22px rgba(15,29,58,.06); }
.stTextArea textarea { border-radius:14px !important; border:1.5px solid #d3dcee !important; font-size:1rem !important; padding:14px !important; background:#fbfcff !important; line-height:1.55; }
.stTextArea textarea:focus { border-color:var(--blue) !important; box-shadow:0 0 0 4px rgba(37,99,235,.14) !important; }
.stButton > button, .stDownloadButton > button { border-radius:12px; font-weight:600; padding:.55rem 1.2rem; border:1px solid #d3dcee; transition:all .15s; background:#fff; color:var(--ink); }
.stButton > button:hover, .stDownloadButton > button:hover { border-color:var(--blue); color:var(--blue); transform:translateY(-1px); }
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] { background:linear-gradient(135deg,#2563eb,#0a2a66) !important; border:none !important; color:#fff !important; box-shadow:0 8px 20px rgba(37,99,235,.35) !important; }
.stButton > button[kind="primary"] *, .stButton > button[data-testid="stBaseButton-primary"] * { color:#fff !important; }
.stButton > button[kind="primary"]:hover { box-shadow:0 12px 26px rgba(37,99,235,.45) !important; color:#fff !important; }
div[data-testid="stRadio"] label p { font-weight:600; }

.vcard { display:flex; align-items:center; gap:22px; border-radius:22px; padding:24px 26px; color:#fff; box-shadow:0 18px 40px rgba(15,29,58,.18); animation:fadeUp .5s ease both; flex-wrap:wrap; }
.vcard .badge { width:64px; height:64px; border-radius:20px; background:rgba(255,255,255,.2); display:flex; align-items:center; justify-content:center; }
.vcard .v { font-size:2rem; font-weight:800; line-height:1.1; color:#fff; }
.vcard .t { font-size:.82rem; letter-spacing:.09em; text-transform:uppercase; opacity:.85; font-weight:700; color:#fff; }
.vcard .tag { font-size:.9rem; opacity:.9; margin-top:4px; color:#fff; }
.vcard .ring { margin-left:auto; position:relative; width:92px; height:92px; }
.vcard .ring b { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; font-size:1.25rem; font-weight:800; color:#fff; }
.vcard .ring small { position:absolute; left:0; right:0; bottom:-18px; text-align:center; font-size:.68rem; letter-spacing:.08em; text-transform:uppercase; opacity:.85; color:#fff; }

.ev { background:#fff; border:1px solid var(--line); border-left-width:5px; border-radius:16px; padding:16px 18px; margin-bottom:12px; box-shadow:0 2px 10px rgba(15,29,58,.05); transition:all .18s; animation:fadeUp .4s ease both; }
.ev:hover { box-shadow:0 12px 26px rgba(15,29,58,.1); transform:translateY(-2px); }
.ev-top { display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:6px; flex-wrap:wrap; }
.ev-pub { font-weight:700; color:var(--ink); font-size:.96rem; }
.badge { display:inline-block; padding:3px 10px; border-radius:999px; font-size:.66rem; font-weight:700; letter-spacing:.07em; }
.badge.used { background:#e6f4ea; color:#188038; margin-left:6px; } .badge.unused { background:#eef1f6; color:#7a89a8; margin-left:6px; }
.ev-title { font-size:1.02rem; font-weight:600; color:var(--navy); margin:2px 0 6px; line-height:1.4; }
.ev-snip { font-size:.88rem; color:#566583; line-height:1.55; margin-bottom:10px; }
.meta { display:flex; gap:8px; flex-wrap:wrap; align-items:center; font-size:.78rem; color:#566583; }
.chip { background:#f0f4fb; border-radius:9px; padding:4px 10px; }
.ev a { color:var(--blue); font-weight:700; text-decoration:none; font-size:.86rem; } .ev a:hover { text-decoration:underline; }
.hash { font-family:Consolas,monospace; font-size:.73rem; color:#7a89a8; }

.bar-row { display:flex; align-items:center; gap:10px; margin:8px 0; font-size:.8rem; color:#3c4a68; }
.bar-name { width:42%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.bar-track { flex:1; height:12px; background:#edf1f9; border-radius:999px; overflow:hidden; }
.bar-fill { height:100%; border-radius:999px; animation:grow .9s ease both; }
.bar-val { width:46px; text-align:right; font-weight:700; }

/* ---------- Dashboard ---------- */
.kpi { background:#fff; border:1px solid var(--line); border-radius:18px; padding:18px 20px; box-shadow:0 2px 10px rgba(15,29,58,.05); position:relative; overflow:hidden; animation:fadeUp .45s ease both; }
.kpi::before { content:""; position:absolute; left:0; top:0; bottom:0; width:5px; background:var(--accent,#2563eb); }
.kpi .k { font-size:.72rem; letter-spacing:.09em; text-transform:uppercase; color:#7a89a8; font-weight:700; }
.kpi .n { font-size:2.1rem; font-weight:800; margin-top:4px; letter-spacing:-.02em; }
.kpi .d { font-size:.8rem; color:var(--muted); margin-top:2px; }
.donut-wrap { display:flex; align-items:center; gap:26px; flex-wrap:wrap; }
.legend div { display:flex; align-items:center; gap:10px; margin:7px 0; font-size:.9rem; }
.legend i { width:12px; height:12px; border-radius:4px; display:inline-block; }
.legend b { margin-left:auto; padding-left:16px; }
.act { display:flex; align-items:center; gap:14px; padding:12px 0; border-bottom:1px solid #eef1f8; }
.act:last-child { border-bottom:none; }
.act .dotv { width:10px; height:10px; border-radius:50%; flex:none; }
.act .c { flex:1; font-size:.92rem; color:var(--ink); min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.act .m { font-size:.76rem; color:#7a89a8; white-space:nowrap; }
.vpill { font-size:.7rem; font-weight:700; padding:3px 10px; border-radius:999px; letter-spacing:.04em; white-space:nowrap; }

.empty { text-align:center; color:var(--muted); padding:46px 16px; background:#fff; border:1px dashed #c8d4ee; border-radius:20px; }
.empty .big { width:64px; height:64px; margin:0 auto 12px; border-radius:20px; background:#e8f0ff; display:flex; align-items:center; justify-content:center; }
.empty b { color:var(--ink); display:block; font-size:1.05rem; margin-bottom:4px; }

.arch { display:grid; gap:10px; }
.arch .layer { display:flex; gap:12px; align-items:center; background:#fff; border:1px solid var(--line); border-radius:14px; padding:14px 16px; }
.arch .layer .tag { font-size:.68rem; font-weight:800; letter-spacing:.1em; color:#fff; background:var(--navy); border-radius:8px; padding:5px 9px; min-width:92px; text-align:center; }
.arch .layer .tag.b { background:var(--blue); } .arch .layer .tag.g { background:#00796b; }
.arch .layer span { font-size:.9rem; color:#3c4a68; }
@media (max-width:768px) { .vcard .ring { margin-left:0; } .bar-name { width:34%; } .block-container { padding-left:1rem; padding-right:1rem; } }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)
