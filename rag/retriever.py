"""Policy search: BM25 keyword ranking over rag/chunks.json (built by rag/build_chunks.py).
ponytail: keyword search, no embeddings; fine for a few policy PDFs. Swap in pgvector if the library grows."""
import json
import math
import os
import re
from collections import Counter

CHUNKS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chunks.json")
STOP = set("""a an the and or of to in on for is are was be by with as at it this that from if any not no
do does i my me we our you your can will would should what which how who when where why there their
under policy insurance cover covered""".split())
_index = None


def _tokens(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]


def _load():
    global _index
    if _index is None:
        with open(CHUNKS_PATH, encoding="utf-8") as f:
            chunks = json.load(f)
        docs = [Counter(_tokens(c["text"])) for c in chunks]
        df = Counter(w for d in docs for w in d)
        avg = sum(sum(d.values()) for d in docs) / max(len(docs), 1)
        _index = (chunks, docs, df, avg)
    return _index


def search(query, k=5, k1=1.5, b=0.75):
    """Top-k chunks as dicts: {"text", "source", "page"}."""
    chunks, docs, df, avg = _load()
    n, terms = len(docs), set(_tokens(query))
    scores = []
    for i, d in enumerate(docs):
        length, s = sum(d.values()), 0.0
        for t in terms:
            if t in d:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * d[t] * (k1 + 1) / (d[t] + k1 * (1 - b + b * length / avg))
        if s:
            scores.append((s, i))
    return [chunks[i] for _, i in sorted(scores, reverse=True)[:k]]


if __name__ == "__main__":
    for r in search("is theft covered under comprehensive?", k=3):
        print(f"--- {r['source']} p{r['page']}\n{r['text'][:300]}\n")
