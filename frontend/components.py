"""Reusable UI components. All dynamic text from the web or the user is HTML-escaped before rendering."""
import html
import json
import math
from collections import Counter
from datetime import datetime
from urllib.parse import urlparse

import streamlit as st

from backend.credibility import domain_of
from .icons import icon
from .styles import TYPE_STYLE, VERDICT_STYLE

PROJECT_NAME = "Multi-Source Fact Verification Framework"
STAGES = [("input", "Claim Input", "Text, headline, article or URL"),
          ("database", "Evidence Retrieval", "Fact-check API · News · Wikipedia"),
          ("bars", "Evidence Ranking", "MiniLM embeddings + FAISS"),
          ("sparkles", "AI Verification", "Gemini RAG / rule-based fallback"),
          ("shield", "Final Verdict", "Verdict, confidence, evidence")]


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


def safe_href(url: str) -> str:
    """Only allow http(s) links (evidence URLs come from the internet)."""
    p = urlparse(url or "")
    return html.escape(url, quote=True) if p.scheme in ("http", "https") and p.netloc else ""


def evidence_link(e: dict) -> str:
    return e.get("link") or e.get("url") or ""


def cred_color(v: float) -> str:
    return "#188038" if v >= 0.85 else ("#e37400" if v >= 0.6 else "#d93025")


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def md(h: str):
    st.markdown(h, unsafe_allow_html=True)


# ---------------------------------------------------------------- page chrome
def page_header(ic: str, title: str, sub: str):
    md(f'<div class="page-h"><div class="badge-ic">{icon(ic, 24, "#ffffff")}</div><h1>{esc(title)}</h1></div>'
       f'<div class="page-sub">{esc(sub)}</div>')


def section(title: str, sub: str = ""):
    md(f'<div class="sec-h">{esc(title)}</div>' + (f'<div class="sec-s">{esc(sub)}</div>' if sub else ""))


def empty_state(ic: str, title: str, text: str):
    md(f'<div class="empty"><div class="big">{icon(ic, 30, "#2563eb")}</div><b>{esc(title)}</b>{esc(text)}</div>')


def workflow_html(states=None) -> str:
    """states: optional list of 5 values in {'', 'done', 'active', 'err'} (used for the live loading animation)."""
    states = states or [""] * len(STAGES)
    out = ['<div class="flow">']
    for i, ((ic, t, d), s) in enumerate(zip(STAGES, states), 1):
        glyph = "check" if s == "done" else ("x" if s == "err" else ic)
        col = {"done": "#188038", "err": "#d93025"}.get(s, "#0a2a66")
        out.append(f'<div class="step {s}" style="animation-delay:{i*0.06:.2f}s"><div class="n">{i}</div>'
                   f'<div class="ic-box">{icon(glyph, 24, col)}</div><b>{esc(t)}</b><span>{esc(d)}</span></div>')
    out.append("</div>")
    return "".join(out)


def feature_cards(items):
    out = ['<div class="grid g3">']
    for i, (ic, t, d) in enumerate(items):
        out.append(f'<div class="card hover" style="animation-delay:{i*0.05:.2f}s"><div class="ic-box">{icon(ic, 24, "#2563eb")}</div><h4>{esc(t)}</h4><p>{esc(d)}</p></div>')
    out.append("</div>")
    md("".join(out))


def tech_chips(items):
    md('<div class="techs">' + "".join(
        f'<div class="tech">{icon(ic, 20, "#2563eb")}<div>{esc(n)}<small>{esc(role)}</small></div></div>' for ic, n, role in items) + "</div>")


# ---------------------------------------------------------------- verdicts & results
def _ring(pct: int, color: str = "#fff") -> str:
    r, c = 40, 2 * math.pi * 40
    return (f'<svg width="92" height="92" viewBox="0 0 92 92"><circle cx="46" cy="46" r="{r}" fill="none" stroke="rgba(255,255,255,.28)" stroke-width="9"/>'
            f'<circle cx="46" cy="46" r="{r}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" '
            f'stroke-dasharray="{c * pct / 100:.1f} {c:.1f}" transform="rotate(-90 46 46)"/></svg>')


def verdict_card(result: dict):
    v = result.get("verdict", "Unverified")
    s = VERDICT_STYLE.get(v, VERDICT_STYLE["Unverified"])
    try:
        conf = max(0, min(100, int(result.get("confidence", 0))))
    except (TypeError, ValueError):
        conf = 0
    md(f"""<div class="vcard" style="background:{s['grad']}">
      <div class="badge">{icon(s['icon'], 34, '#ffffff')}</div>
      <div><div class="t">Final verdict</div><div class="v">{esc(v)}</div><div class="tag">{esc(s['tag'])}</div></div>
      <div class="ring">{_ring(conf)}<b>{conf}%</b><small>Confidence</small></div></div>""")


def info_card(title: str, body: str, ic: str = ""):
    head = f'{icon(ic, 18, "#2563eb")} ' if ic else ""
    md(f'<div class="card" style="margin-bottom:14px"><div class="lbl">{head}{esc(title)}</div><div class="body-text">{esc(body)}</div></div>')


def claim_card(title: str, body: str):
    md(f'<div class="card" style="margin-bottom:14px"><div class="lbl">{esc(title)}</div><div class="claim-text">{esc(body)}</div></div>')


def evidence_card(idx: int, e: dict, used: bool):
    ts = TYPE_STYLE.get(e.get("type"), {"color": "#5f6368", "bg": "#eceff1", "label": esc(e.get("type", "OTHER")).upper(), "icon": "file"})
    pub = e.get("publisher") or domain_of(e.get("url", "")) or "Unknown source"
    href = safe_href(evidence_link(e))
    link_html = (f'<a href="{href}" target="_blank" rel="noopener noreferrer">Open original source ↗</a>' if href
                 else '<span class="chip">No link available</span>')
    rating = f'<span class="chip">Rating: <b>{esc(e["rating"])}</b></span>' if e.get("rating") else ""
    used_b = '<span class="badge used">CITED BY VERIFIER</span>' if used else '<span class="badge unused">NOT CITED</span>'
    cred = float(e.get("credibility", 0))
    md(f"""
    <div class="ev" style="border-left-color:{ts['color']}">
      <div class="ev-top"><div>{icon(ts['icon'], 18, ts['color'])} <span class="ev-pub">[{idx}] {esc(pub)}</span>
        <span class="badge" style="background:{ts['bg']};color:{ts['color']};margin-left:8px">{ts['label']}</span>{used_b}</div></div>
      <div class="ev-title">{esc(e.get('title',''))}</div>
      <div class="ev-snip">{esc((e.get('text') or '')[:400])}</div>
      <div class="meta">
        <span class="chip">Credibility <b style="color:{cred_color(cred)}">{cred:.2f}</b></span>
        <span class="chip">Similarity <b>{float(e.get('similarity',0)):.2f}</b></span>
        <span class="chip">📅 {esc(e.get('date') or 'Not available')}</span>{rating}
        <span class="chip hash">SHA-256 {esc(e.get('sha256',''))}</span></div>
      <div style="margin-top:10px">{link_html}</div></div>""")


def bar_chart(title: str, rows, max_val: float = 1.0, fmt="{:.2f}", color_fn=None, default_color="#2563eb"):
    """rows: list of (label, value). Values are the real backend numbers."""
    if not rows:
        return
    out = [f'<div class="card"><div class="lbl">{esc(title)}</div>']
    for label, val in rows:
        pct = 0 if max_val == 0 else max(0, min(100, 100 * val / max_val))
        col = color_fn(val) if color_fn else default_color
        out.append(f'<div class="bar-row"><div class="bar-name" title="{esc(label)}">{esc(label)}</div>'
                   f'<div class="bar-track"><div class="bar-fill" style="width:{pct:.0f}%;background:{col}"></div></div>'
                   f'<div class="bar-val">{fmt.format(val)}</div></div>')
    out.append("</div>")
    md("".join(out))


def source_analysis(ranked: list):
    if not ranked:
        return
    c1, c2, c3 = st.columns(3)
    counts = Counter(e["type"] for e in ranked)
    with c1:
        bar_chart("Evidence by source type", list(counts.items()), max_val=max(counts.values()), fmt="{:.0f}")
    labels = [f"[{i}] {e.get('publisher') or domain_of(e.get('url',''))}" for i, e in enumerate(ranked, 1)]
    with c2:
        bar_chart("Source credibility", [(l, e["credibility"]) for l, e in zip(labels, ranked)], color_fn=cred_color)
    with c3:
        bar_chart("Similarity to claim", [(l, e["similarity"]) for l, e in zip(labels, ranked)], default_color="#7c5cff")


def copy_button(text: str, label: str = "📋 Copy summary"):
    """Copies verdict + explanation to the clipboard (browser-side JS; execCommand fallback inside the iframe)."""
    payload = json.dumps(text).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    page = (f"""
    <button id="b" style="font-family:Inter,Segoe UI,Arial,sans-serif;font-weight:600;font-size:14px;width:100%;
      padding:9px 14px;border-radius:12px;border:1px solid #d3dcee;background:#fff;color:#0f1d3a;cursor:pointer">{label}</button>
    <script>
    const t = {payload};
    const b = document.getElementById('b');
    function done(ok) {{ b.textContent = ok ? '✅ Copied!' : '⚠️ Copy blocked by browser'; setTimeout(()=>b.textContent='{label}', 2000); }}
    function fallback() {{ const a=document.createElement('textarea'); a.value=t; document.body.appendChild(a); a.select();
      let ok=false; try {{ ok=document.execCommand('copy'); }} catch(e) {{}} document.body.removeChild(a); done(ok); }}
    b.onclick = () => {{ if (navigator.clipboard && window.isSecureContext) {{ navigator.clipboard.writeText(t).then(()=>done(true), fallback); }} else fallback(); }};
    </script>""")
    if hasattr(st, "iframe"):          # newer Streamlit (components.v1.html is deprecated)
        st.iframe(page, height=48)
    else:                              # older Streamlit
        import streamlit.components.v1 as components
        components.html(page, height=48)


def summary_text(entry: dict) -> str:
    r = entry["result"]
    return (f"Claim: {entry['claim']}\nVerdict: {r.get('verdict','Unverified')} "
            f"(confidence {r.get('confidence',0)}%)\nExplanation: {r.get('reasoning','')}")


# ---------------------------------------------------------------- dashboard widgets
def kpi(label: str, value, detail: str = "", accent: str = "#2563eb"):
    return (f'<div class="kpi" style="--accent:{accent}"><div class="k">{esc(label)}</div>'
            f'<div class="n">{esc(value)}</div><div class="d">{esc(detail)}</div></div>')


def donut(counts: dict, total: int):
    """SVG donut of the real verdict counts."""
    r, C = 70, 2 * math.pi * 70
    segs, off = [], 0.0
    for v, n in counts.items():
        if n:
            frac = n / total
            segs.append(f'<circle cx="90" cy="90" r="{r}" fill="none" stroke="{VERDICT_STYLE[v]["color"]}" stroke-width="26" '
                        f'stroke-dasharray="{C*frac:.2f} {C:.2f}" stroke-dashoffset="{-off:.2f}" transform="rotate(-90 90 90)"/>')
            off += C * frac
    legend = "".join(f'<div><i style="background:{VERDICT_STYLE[v]["color"]}"></i>{esc(v)}<b>{n} · {100*n/total:.0f}%</b></div>' for v, n in counts.items())
    md(f'<div class="card"><div class="lbl">Verdict distribution</div><div class="donut-wrap">'
       f'<svg width="180" height="180" viewBox="0 0 180 180"><circle cx="90" cy="90" r="{r}" fill="none" stroke="#edf1f9" stroke-width="26"/>{"".join(segs)}'
       f'<text x="90" y="88" text-anchor="middle" font-size="30" font-weight="800" fill="#0f1d3a">{total}</text>'
       f'<text x="90" y="110" text-anchor="middle" font-size="11" fill="#7a89a8" letter-spacing="1.2">CLAIMS</text></svg>'
       f'<div class="legend" style="flex:1;min-width:200px">{legend}</div></div></div>')


def verdict_pill(v: str) -> str:
    s = VERDICT_STYLE.get(v, VERDICT_STYLE["Unverified"])
    return f'<span class="vpill" style="background:{s["bg"]};color:{s["color"]}">{esc(v)}</span>'


def activity_list(entries):
    rows = []
    for h in entries:
        v = h["result"].get("verdict", "Unverified")
        col = VERDICT_STYLE.get(v, VERDICT_STYLE["Unverified"])["color"]
        rows.append(f'<div class="act"><span class="dotv" style="background:{col}"></span><div class="c">{esc(h["claim"][:120])}</div>'
                    f'{verdict_pill(v)}<div class="m">{esc(h["result"].get("confidence", 0))}% · {esc(h["timestamp"])}</div></div>')
    md(f'<div class="card"><div class="lbl">Recent verification activity</div>{"".join(rows)}</div>')
