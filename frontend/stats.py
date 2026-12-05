"""Dashboard statistics. Pure functions over the REAL verification history kept in session_state;
nothing here invents data: an empty history yields zeros and the UI shows an empty state."""
from collections import Counter

VERDICTS = ("True", "False", "Partially True", "Unverified")


def engine_group(engine: str) -> str:
    e = (engine or "").lower()
    return "Gemini RAG" if e.startswith("gemini") else ("Rule-based fallback" if e else "Unknown")


def summarize(history: list) -> dict:
    total = len(history)
    counts = {v: 0 for v in VERDICTS}
    conf_sum = {v: 0 for v in VERDICTS}
    sources, engines = Counter(), Counter()
    ev_total = retrieved = 0
    all_conf = []
    for h in history:
        r = h.get("result", {})
        v = r.get("verdict", "Unverified")
        v = v if v in counts else "Unverified"
        counts[v] += 1
        try:
            c = int(r.get("confidence", 0))
        except (TypeError, ValueError):
            c = 0
        conf_sum[v] += c
        all_conf.append(c)
        for e in h.get("ranked", []):
            sources[e.get("type", "Other")] += 1
        ev_total += len(h.get("ranked", []))
        retrieved += int(h.get("retrieved_count", 0) or 0)
        engines[engine_group(h.get("engine", ""))] += 1
    pct = {v: (100.0 * counts[v] / total if total else 0.0) for v in VERDICTS}
    avg_by = {v: (conf_sum[v] / counts[v] if counts[v] else None) for v in VERDICTS}
    return {"total": total, "counts": counts, "pct": pct, "avg_conf": (sum(all_conf) / total if total else None),
            "avg_conf_by_verdict": avg_by, "sources": dict(sources), "engines": dict(engines),
            "evidence_ranked": ev_total, "evidence_retrieved": retrieved}


def filter_history(history: list, query: str = "", verdicts=None) -> list:
    """Returns [(original_index, entry)], newest first, filtered by claim text and verdict."""
    q = (query or "").strip().lower()
    out = []
    for i in range(len(history) - 1, -1, -1):
        h = history[i]
        v = h.get("result", {}).get("verdict", "Unverified")
        if verdicts and v not in verdicts:
            continue
        if q and q not in h.get("claim", "").lower() and q not in h.get("input", "").lower():
            continue
        out.append((i, h))
    return out


def history_csv(history: list) -> str:
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["timestamp", "claim", "verdict", "confidence", "engine", "input_type", "evidence_retrieved", "evidence_ranked"])
    for h in history:
        r = h.get("result", {})
        w.writerow([h.get("timestamp", ""), h.get("claim", ""), r.get("verdict", ""), r.get("confidence", ""),
                    h.get("engine", ""), h.get("input_type", ""), h.get("retrieved_count", ""), len(h.get("ranked", []))])
    return buf.getvalue()
