"""Feature 3: plain-text verification report built from the actual stored verification result."""
from .components import PROJECT_NAME, evidence_link


def build_report(entry: dict) -> str:
    r = entry["result"]
    L = [PROJECT_NAME, "=" * len(PROJECT_NAME), "VERIFICATION REPORT", "",
         f"Verification date/time : {entry['timestamp']}",
         f"Verification engine    : {entry['engine']}",
         f"Input type             : {entry['input_type']}",
         "", "INPUT", "-----", entry["input"], "",
         "EXTRACTED CLAIM", "---------------", entry["claim"], "",
         "VERDICT", "-------",
         f"Verdict    : {r.get('verdict','Unverified')}",
         f"Confidence : {r.get('confidence',0)}%", "",
         "EXPLANATION", "-----------", str(r.get("reasoning", "")), "",
         "CONFLICTING INFORMATION", "-----------------------", str(r.get("conflicts", "None")), ""]
    if entry.get("llm_error"):
        L += ["ENGINE NOTES", "------------", entry["llm_error"], ""]
    if entry.get("source_errors"):
        L += ["SOURCE ERRORS", "-------------"] + entry["source_errors"] + [""]
    cited = set(r.get("supporting") or [])
    L += [f"EVIDENCE ({len(entry['ranked'])} ranked items; {entry['retrieved_count']} retrieved)",
          "-" * 40]
    if not entry["ranked"]:
        L.append("No relevant evidence passed the similarity threshold.")
    for i, e in enumerate(entry["ranked"], 1):
        L += [f"[{i}] {e.get('publisher') or 'Unknown'}  ({e.get('type')})" + ("  *cited by verifier*" if i in cited else ""),
              f"    Title       : {e.get('title','')}",
              f"    Credibility : {e.get('credibility',0):.2f}",
              f"    Similarity  : {e.get('similarity',0):.2f}",
              f"    Rating      : {e.get('rating') or '-'}",
              f"    Date        : {e.get('date') or 'Not available'}",
              f"    SHA-256     : {e.get('sha256','')}",
              f"    Link        : {evidence_link(e)}", ""]
    return "\n".join(L)
