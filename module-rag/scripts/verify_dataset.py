"""Checks that data/raw/*.md still says exactly what the source files say.

Two checks:

  STRUCTURAL  every body line of a converted document must appear verbatim in
              the text extracted from its PDF/DOCX. This makes transcription
              drift impossible to introduce by accident.

  FACTUAL     the authored documents (the English translation and the two
              derived notes) are not substrings of anything, so each one
              declares the facts it carries in data/annotations/facts.yaml, and
              every declared fact is checked against the source extraction.
              A translated figure that does not exist in the Kazakh original
              fails the build.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
EXTRACTED = ROOT / "data" / "extracted"
FACTS = ROOT / "data" / "annotations" / "facts.yaml"

FRONT = re.compile(r"^---\s*\n.*?\n---\s*\n", re.DOTALL)


ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"))
BULLETS = str.maketrans({"\u2022": "-", "\u25cf": "-", "\u25aa": "-", "\u2219": "-"})


def norm(s: str) -> str:
    """Comparison form for both sides of the check.

    The PDFs carry zero-width joiners inside list markers ("1)<ZWSP> Must be
    made on time") and use several bullet glyphs; the converter strips them, so
    the verifier strips them too and compares like with like.
    """
    s = unicodedata.normalize("NFKC", s).translate(ZERO_WIDTH).translate(BULLETS)
    for a, b in (("\u2019", "'"), ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip().lower()


def body_lines(md_path: Path) -> list[str]:
    text = FRONT.sub("", md_path.read_text(encoding="utf-8"))
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("## "):
            continue
        out.append(line)
    return out


def check_structural() -> tuple[int, list[str]]:
    failures: list[str] = []
    checked = 0
    for extract_path in sorted(EXTRACTED.glob("*.txt")):
        doc_id = extract_path.stem
        md = RAW / f"{doc_id}.md"
        if not md.exists():
            failures.append(f"{doc_id}: no converted markdown")
            continue
        haystack = norm(extract_path.read_text(encoding="utf-8"))
        for line in body_lines(md):
            checked += 1
            if norm(line) not in haystack:
                failures.append(f"{doc_id}: line not found in source -> {line[:90]!r}")
    return checked, failures


def check_facts() -> tuple[int, list[str]]:
    if not FACTS.exists():
        return 0, [f"missing {FACTS}"]
    spec = yaml.safe_load(FACTS.read_text(encoding="utf-8")) or {}
    failures: list[str] = []
    checked = 0
    cache: dict[str, str] = {}

    def haystack_for(name: str) -> str | None:
        if name not in cache:
            src = EXTRACTED / f"{name}.txt"
            if not src.exists():
                return None
            cache[name] = norm(src.read_text(encoding="utf-8"))
        return cache[name]

    for doc_id, entry in spec.items():
        md = RAW / f"{doc_id}.md"
        md_text = norm(md.read_text(encoding="utf-8")) if md.exists() else ""
        default_src = entry.get("verify_against")
        for fact in entry.get("facts", []):
            checked += 1
            src_name = fact.get("verify_against", default_src)
            haystack = haystack_for(src_name)
            if haystack is None:
                failures.append(f"{doc_id}: missing extraction {src_name}.txt")
                continue
            needle = norm(str(fact["in_source"]))
            if needle not in haystack:
                failures.append(
                    f"{doc_id}: {fact['label']} - {needle[:60]!r} absent from {src_name}"
                )
                continue
            if "in_doc" in fact and norm(str(fact["in_doc"])) not in md_text:
                failures.append(
                    f"{doc_id}: {fact['label']} - rendered form "
                    f"{norm(str(fact['in_doc']))[:60]!r} absent from {md.name}"
                )
    return checked, failures


def main() -> int:
    s_checked, s_fail = check_structural()
    f_checked, f_fail = check_facts()

    print(f"STRUCTURAL : {s_checked} body lines checked against source extractions")
    print(f"FACTUAL    : {f_checked} declared facts checked")
    failures = s_fail + f_fail
    if failures:
        print(f"\nFAILED ({len(failures)}):")
        for f in failures[:40]:
            print(f"  - {f}")
        if len(failures) > 40:
            print(f"  ... and {len(failures) - 40} more")
        return 1
    print("\nOK - dataset matches the source documents")
    return 0


if __name__ == "__main__":
    sys.exit(main())
