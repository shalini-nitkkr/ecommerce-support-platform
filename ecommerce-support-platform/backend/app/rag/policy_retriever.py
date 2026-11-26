"""Lightweight local RAG: keyword retrieval (BM25-style scoring) over refund_policy.md.

Why not a vector DB? The policy is one short, inspectable markdown file. Keyword retrieval is
deterministic, has no model download, works offline in Docker and is easy to unit test.
The document is split into chunks by '## ' headings; a chunk's score is computed with BM25.
"""
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

POLICY_PATH = Path(__file__).resolve().parents[2] / "data" / "refund_policy.md"
_STOP = {"the", "a", "an", "of", "to", "and", "or", "is", "are", "be", "can", "for", "in", "on", "it", "my",
         "i", "me", "this", "that", "with", "do", "does", "how", "what", "if", "by", "at", "as", "from"}


@dataclass
class PolicyChunk:
    section: str
    text: str
    score: float = 0.0


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9₹]+", text.lower())
    return [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in words if w not in _STOP]


@lru_cache
def _load_chunks(path: str = str(POLICY_PATH)) -> tuple[PolicyChunk, ...]:
    raw = Path(path).read_text(encoding="utf-8")
    chunks: list[PolicyChunk] = []
    for block in re.split(r"^## ", raw, flags=re.MULTILINE)[1:]:
        title, _, body = block.partition("\n")
        chunks.append(PolicyChunk(section=title.strip(), text=body.strip()))
    return tuple(chunks)


def search_policy(query: str, category: str | None = None, k: int = 3) -> list[PolicyChunk]:
    chunks = _load_chunks()
    q_tokens = _tokens(f"{query} {category or ''}")
    if not q_tokens:
        return []
    docs = [_tokens(f"{c.section} {c.section} {c.text}") for c in chunks]
    avg_len = sum(len(d) for d in docs) / max(len(docs), 1)
    n = len(docs)
    results: list[PolicyChunk] = []
    for chunk, doc in zip(chunks, docs):
        score = 0.0
        for term in set(q_tokens):
            tf = doc.count(term)
            if not tf:
                continue
            df = sum(1 for d in docs if term in d)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            score += idf * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * len(doc) / avg_len))
        if score > 0:
            results.append(PolicyChunk(chunk.section, chunk.text, round(score, 3)))
    results.sort(key=lambda c: c.score, reverse=True)
    return results[:k]


def category_rule_line(category: str) -> str | None:
    """Returns the single sentence about a category's return window (shown to customers)."""
    chunk = next((c for c in _load_chunks() if c.section == "Return Window by Category"), None)
    if not chunk:
        return None
    key = {"FASHION": "fashion", "HOME": "home", "SPORTS": "sports", "BEAUTY": "beauty", "GROCERY": "grocery"}.get(
        category.upper(), category.lower())
    for line in chunk.text.splitlines():
        if line.lower().startswith(key):
            return line.strip()
    return None
