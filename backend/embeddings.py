"""Module 4: Sentence-Transformer embeddings + FAISS ranking (unchanged from original app.py)."""
import numpy as np  # noqa: F401  (kept as in original imports)
import streamlit as st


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
