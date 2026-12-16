"""Seeded query perturbations for the robustness conditions.

  original    the question as written
  paraphrase  the hand-written paraphrase stored in the dataset
  typos       keyboard-style typos: each eligible word (>3 letters, no digits)
              is corrupted with probability TYPO_WORD_RATE by one of
              swap / drop / double / neighbour-key substitution
  noisy       chat-style noise: lower-cased, punctuation stripped, a filler
              word inserted, and a conversational prefix and suffix added

Every perturbation is a pure function of (question id, text, seed), using
zlib.crc32 rather than hash() so it is stable across processes.
"""
from __future__ import annotations

import random
import re
import zlib

TYPO_WORD_RATE = 0.25

_NEIGHBOURS = {
    "a": "qs", "b": "vn", "c": "xv", "d": "sf", "e": "wr", "f": "dg", "g": "fh", "h": "gj",
    "i": "uo", "j": "hk", "k": "jl", "l": "k", "m": "n", "n": "bm", "o": "ip", "p": "o",
    "q": "w", "r": "et", "s": "ad", "t": "ry", "u": "yi", "v": "cb", "w": "qe", "x": "zc",
    "y": "tu", "z": "x",
}
_PREFIXES = ["hey quick question", "sorry if this is dumb but", "ok so", "hi", "um can you tell me"]
_SUFFIXES = ["thanks", "pls", "asap thx", "i'm confused", "lol"]
_FILLERS = ["like", "um", "basically", "actually"]


def _rng(qid: str, text: str, seed: int, salt: str) -> random.Random:
    return random.Random(zlib.crc32(f"{seed}|{salt}|{qid}|{text}".encode("utf-8")))


def _typo(word: str, rng: random.Random) -> str:
    i = rng.randrange(len(word) - 1)
    op = rng.choice(("swap", "drop", "double", "neighbour"))
    if op == "swap":
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    if op == "drop":
        return word[:i] + word[i + 1:]
    if op == "double":
        return word[:i] + word[i] + word[i:]
    ch = word[i].lower()
    sub = rng.choice(_NEIGHBOURS.get(ch, ch))
    return word[:i] + sub + word[i + 1:]


def typos(qid: str, text: str, seed: int, rate: float = TYPO_WORD_RATE) -> str:
    rng = _rng(qid, text, seed, "typos")
    out = []
    for tok in re.split(r"(\s+)", text):
        core = tok.strip("?,.!")
        if len(core) > 3 and core.isalpha() and rng.random() < rate:
            tok = tok.replace(core, _typo(core, rng), 1)
        out.append(tok)
    result = "".join(out)
    # Guarantee at least one typo so the condition always differs from original.
    if result == text:
        words = [w for w in re.findall(r"\w+", text) if len(w) > 3 and w.isalpha()]
        if words:
            w = rng.choice(words)
            result = text.replace(w, _typo(w, rng), 1)
    return result


def noisy(qid: str, text: str, seed: int) -> str:
    rng = _rng(qid, text, seed, "noisy")
    words = re.sub(r"[?!.]", "", text).lower().split()
    if len(words) > 2:
        words.insert(rng.randrange(1, len(words)), rng.choice(_FILLERS))
    return f"{rng.choice(_PREFIXES)} {' '.join(words)} {rng.choice(_SUFFIXES)}"


def variant(q: dict, name: str, seed: int) -> str:
    if name == "original":
        return q["question"]
    if name == "paraphrase":
        return q["paraphrase"]
    if name == "typos":
        return typos(q["id"], q["question"], seed)
    if name == "noisy":
        return noisy(q["id"], q["question"], seed)
    raise ValueError(f"unknown query variant: {name}")
