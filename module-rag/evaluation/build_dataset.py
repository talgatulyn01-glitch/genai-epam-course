"""Validate (and summarise) evaluation/dataset/eval_set.json.

    python evaluation/build_dataset.py --validate

How the dataset was built: questions, reference answers, paraphrases and
evidence quotes were hand-authored from data/raw/*.md (the indexed corpus).
q01-q35 reuse data/eval/questions.jsonl; n*/a*/u* are new. This script is the
guard rail: every evidence alternative must occur (after normalisation) in at
least one *section body* of the corpus, which is exactly the text chunks are
cut from - so a covered quote is guaranteed to be retrievable. It also checks
ids, categories and the answerable/evidence contract, and prints the mix.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evaluation  # noqa: E402,F401  (console + sys.path setup)
from evaluation.metrics import normalize  # noqa: E402
from syllabus_rag.chunking import parse_document  # noqa: E402
from syllabus_rag.config import settings  # noqa: E402

DATASET = Path(__file__).resolve().parent / "dataset" / "eval_set.json"
CATEGORIES = {"easy", "multi_hop", "ambiguous", "unanswerable"}


def load_dataset(path: Path = DATASET) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["questions"]


def corpus_lines() -> dict[str, list[str]]:
    """doc_id -> normalised section bodies (line-joined, as chunks see them)."""
    out: dict[str, list[str]] = {}
    for path in sorted(settings.raw_dir.glob("*.md")):
        meta, sections = parse_document(path)
        out[meta["doc_id"]] = [normalize(body) for _, body in sections]
    return out


def validate(questions: list[dict]) -> list[str]:
    errors: list[str] = []
    corpus = corpus_lines()
    seen: set[str] = set()
    for q in questions:
        qid = q.get("id", "?")
        if qid in seen:
            errors.append(f"{qid}: duplicate id")
        seen.add(qid)
        for f in ("question", "paraphrase", "reference_answer", "category", "evidence"):
            if f not in q:
                errors.append(f"{qid}: missing field {f}")
        if q.get("category") not in CATEGORIES:
            errors.append(f"{qid}: bad category {q.get('category')}")
        unans = q.get("category") == "unanswerable"
        if unans and q.get("evidence"):
            errors.append(f"{qid}: unanswerable question must have no evidence")
        if not unans and not q.get("evidence"):
            errors.append(f"{qid}: answerable question needs evidence")
        for i, item in enumerate(q.get("evidence", [])):
            for alt in item:
                n = normalize(alt)
                if not any(n in body for bodies in corpus.values() for body in bodies):
                    errors.append(f"{qid}: evidence[{i}] quote not found in corpus: {alt!r}")
        for d in q.get("gold_docs", []):
            if d not in corpus:
                errors.append(f"{qid}: unknown gold doc {d}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true", help="check every quote against the corpus")
    a = ap.parse_args()
    qs = load_dataset()
    cats = Counter(q["category"] for q in qs)
    tags = Counter(t for q in qs for t in q.get("tags", []))
    langs = Counter(q.get("language", "en") for q in qs)
    n_items = sum(len(q["evidence"]) for q in qs)
    print(f"{len(qs)} questions, {n_items} evidence items")
    print("categories:", dict(sorted(cats.items())))
    print("tags      :", dict(sorted(tags.items())))
    print("languages :", dict(sorted(langs.items())))
    if a.validate:
        errs = validate(qs)
        if errs:
            print(f"\n{len(errs)} problem(s):")
            for e in errs:
                print("  -", e)
            return 1
        print("\nOK: every evidence quote occurs in the corpus; ids and categories are consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
