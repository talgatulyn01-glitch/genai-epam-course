"""Tokenisation shared by the sparse (BM25) index and the offline embedder.

Kazakh is agglutinative: one stem appears in dozens of inflected forms
("емтихан", "емтиханға", "емтиханның", "емтихандар"). Published Kazakh
retrieval benchmarks show that lexical matching with a morphological stemmer is
a strong baseline and that out-of-the-box dense models degrade on exactly this
kind of query, so the lexical arm here gets a light Kazakh suffix stripper.

The stemmer is deliberately conservative and heuristic: it strips a single
suffix layer and never shortens a token below MIN_STEM characters. It is not a
morphological analyser, and it is documented as such in PROJECT.md.
"""
from __future__ import annotations

import math
import re
import unicodedata

MIN_STEM = 4

# Longest-first; one layer is stripped per token.
_KK_SUFFIXES: tuple[str, ...] = (
    # genitive / relational
    "ның", "нің", "дың", "дің", "тың", "тің",
    # ablative
    "нан", "нен", "дан", "ден", "тан", "тен",
    # locative
    "нда", "нде", "да", "де", "та", "те",
    # dative / directional
    "ға", "ге", "қа", "ке", "на", "не",
    # accusative
    "ны", "ні", "ды", "ді", "ты", "ті",
    # instrumental
    "мен", "бен", "пен",
    # plural
    "лар", "лер", "дар", "дер", "тар", "тер",
    # possessive
    "мыз", "міз", "ңыз", "ңіз", "ым", "ім", "ың", "ің",
    # common derivational / participial tails
    "уға", "уды", "ушы", "лық", "лік", "дық", "дік", "тық", "тік",
    "ады", "еді", "йды", "ған", "ген", "қан", "кен", "атын", "етін",
)

_WORD_RE = re.compile(r"[^\W\d_]+|\d+(?:[.,:]\d+)?%?", re.UNICODE)


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).replace("’", "'").lower()


def kk_stem(token: str) -> str:
    """Strip at most one Kazakh suffix layer. Returns the token unchanged for
    non-Cyrillic input or when stripping would leave too short a stem."""
    if len(token) <= MIN_STEM or not any("Ѐ" <= ch <= "ӿ" for ch in token):
        return token
    for suf in _KK_SUFFIXES:
        if token.endswith(suf) and len(token) - len(suf) >= MIN_STEM:
            return token[: -len(suf)]
    return token


def tokenize(text: str, stem: bool = True) -> list[str]:
    toks = _WORD_RE.findall(normalize(text))
    return [kk_stem(t) if stem else t for t in toks]


# --------------------------------------------------------------------------- #
# BM25 sparse vectors, in the layout Qdrant expects with Modifier.IDF:
# stored value = the term-frequency component of BM25 (incl. length
# normalisation); Qdrant multiplies in the IDF at query time.
# --------------------------------------------------------------------------- #
K1 = 1.2
B = 0.75
_UINT32 = 0xFFFFFFFF


def term_id(token: str) -> int:
    """Stable 32-bit id for a token (no vocabulary file to keep in sync)."""
    h = 2166136261
    for ch in token:
        h = ((h ^ ord(ch)) * 16777619) & _UINT32
    return h or 1


def bm25_document_vector(text: str, avg_doc_len: float) -> dict[int, float]:
    toks = tokenize(text)
    if not toks:
        return {}
    counts: dict[int, int] = {}
    for t in toks:
        tid = term_id(t)
        counts[tid] = counts.get(tid, 0) + 1
    dl = len(toks)
    denom_len = K1 * (1 - B + B * (dl / avg_doc_len if avg_doc_len else 1.0))
    return {tid: (tf * (K1 + 1)) / (tf + denom_len) for tid, tf in counts.items()}


def bm25_query_vector(text: str) -> dict[int, float]:
    toks = tokenize(text)
    if not toks:
        return {}
    out: dict[int, float] = {}
    for t in toks:
        out[term_id(t)] = out.get(term_id(t), 0.0) + 1.0
    return out


# --------------------------------------------------------------------------- #
# Offline deterministic embedder support (hashing / "poor man's" embeddings).
# Word unigrams + character 4-grams -> signed hashing -> L2-normalised vector.
# Lexical, not semantic. Present so the pipeline runs with no API key at all.
# --------------------------------------------------------------------------- #
def hashed_vector(text: str, dim: int) -> list[float]:
    vec = [0.0] * dim
    toks = tokenize(text)
    feats: list[str] = list(toks)
    joined = " ".join(toks)
    feats += [joined[i : i + 4] for i in range(max(0, len(joined) - 3))]
    if not feats:
        return vec
    counts: dict[str, int] = {}
    for f in feats:
        counts[f] = counts.get(f, 0) + 1
    for f, c in counts.items():
        tid = term_id(f)
        idx = tid % dim
        sign = 1.0 if (tid >> 16) & 1 else -1.0
        vec[idx] += sign * (1.0 + math.log(c))
    norm = math.sqrt(sum(v * v for v in vec))
    return [v / norm for v in vec] if norm else vec
