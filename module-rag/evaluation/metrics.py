"""Metric formulas. Pure functions, no I/O - unit-tested in tests/test_eval_metrics.py.

Relevance is defined by *evidence items*, not chunk ids, so the gold survives
re-chunking (chunk size is one of the tested operating conditions). An evidence
item is a list of alternative quotes; a retrieved chunk covers the item when its
normalised text contains any one alternative.
"""
from __future__ import annotations

import math
import re
import statistics
from typing import Iterable, Sequence

_DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−"), "-")
_QUOTES = {ord("‘"): "'", ord("’"): "'", ord("“"): '"', ord("”"): '"',
           ord("«"): '"', ord("»"): '"'}
_BULLETS = re.compile(r"[*●•]")
_WS = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Casefold, unify dashes/quotes, drop bullet glyphs, collapse whitespace."""
    t = (text or "").translate(_DASHES).translate(_QUOTES)
    t = _BULLETS.sub(" ", t)
    return _WS.sub(" ", t).strip().casefold()


# ------------------------------------------------------------------ retrieval
def item_coverage(evidence: Sequence[Sequence[str]], chunk_texts: Sequence[str]) -> list[int | None]:
    """For each evidence item, the 1-based rank of the first chunk covering it (None if uncovered)."""
    norm_chunks = [normalize(c) for c in chunk_texts]
    out: list[int | None] = []
    for alternatives in evidence:
        alts = [normalize(a) for a in alternatives]
        rank = next((i + 1 for i, c in enumerate(norm_chunks) if any(a in c for a in alts)), None)
        out.append(rank)
    return out


def chunk_relevance(evidence: Sequence[Sequence[str]], chunk_texts: Sequence[str]) -> list[bool]:
    """Per retrieved chunk: does it contain any evidence quote at all?"""
    alts = [normalize(a) for item in evidence for a in item]
    return [any(a in normalize(c) for a in alts) for c in chunk_texts]


def retrieval_scores(evidence: Sequence[Sequence[str]], chunk_texts: Sequence[str], k: int) -> dict:
    """Per-question retrieval metrics at cut-off k (chunk_texts is the ranked list).

    recall      covered evidence items / all evidence items       (primary)
    hit         at least one evidence item covered
    precision   chunks containing any evidence / k
    rr          1 / rank of first chunk containing any evidence
    ndcg        novelty-gain nDCG: a chunk gains 1 when it covers an item no
                earlier chunk covered; the ideal ranking covers all items in the
                first min(k, n_items) positions
    """
    texts = list(chunk_texts)[:k]
    cov = item_coverage(evidence, texts)
    n = len(evidence)
    covered = sum(1 for r in cov if r is not None)
    rel = chunk_relevance(evidence, texts)
    first = next((i + 1 for i, r in enumerate(rel) if r), None)

    # Novelty gain: chunk i gains 1 if it is the first chunk to cover at least
    # one evidence item (a chunk counts once even if it covers several).
    gains = [0] * len(texts)
    for r in cov:
        if r is not None:
            gains[r - 1] = 1
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(gains))
    ideal_hits = min(k, n)
    idcg = sum(1 / math.log2(i + 2) for i in range(ideal_hits))
    return {
        "recall": covered / n if n else None,
        "hit": float(covered > 0) if n else None,
        "precision": sum(rel) / k if k else None,
        "rr": 1.0 / first if first else 0.0,
        "ndcg": dcg / idcg if idcg else None,
        "missing_items": [i for i, r in enumerate(cov) if r is None],
        "first_relevant_rank": first,
    }


def doc_hit(gold_docs: Iterable[str], retrieved_docs: Iterable[str], aliases: dict[str, str]) -> float | None:
    gold = {aliases.get(d, d) for d in gold_docs}
    if not gold:
        return None
    got = {aliases.get(d, d) for d in retrieved_docs}
    return float(bool(gold & got))


# ----------------------------------------------------------------- generation
def key_fact_match(answer: str, key_facts: Sequence[Sequence[str]]) -> float | None:
    """Judge-free sanity check: every key-fact group has one alternative in the answer."""
    if not key_facts:
        return None
    a = normalize(answer)
    return float(all(any(normalize(alt) in a for alt in group) for group in key_facts))


def forbidden_hit(answer: str, must_not_contain: Sequence[str]) -> bool:
    a = normalize(answer)
    return any(normalize(s) in a for s in must_not_contain)


# ------------------------------------------------------------------ aggregate
def mean(xs: Iterable[float | None]) -> float | None:
    vals = [x for x in xs if x is not None]
    return statistics.fmean(vals) if vals else None


def percentile(xs: Iterable[float], p: float) -> float | None:
    """Linear-interpolated percentile (p in 0..100)."""
    vals = sorted(x for x in xs if x is not None)
    if not vals:
        return None
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * p / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return vals[lo] + (vals[hi] - vals[lo]) * (pos - lo)
