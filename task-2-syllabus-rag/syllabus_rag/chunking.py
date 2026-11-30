"""Markdown (+ YAML front matter) -> annotated, embeddable chunks.

Two design choices worth noting, both driven by this particular dataset:

1. Contextual chunk headers. Four syllabuses from four schools use near
   identical section names ("Grading", "Attendance"), so a bare chunk is
   ambiguous: "Final exam: 20%" could belong to any course. Every chunk is
   therefore embedded with a short provenance header (course code, course
   title, term, section) prepended to its body. The header is part of
   `embed_text`; `text` stays clean for display and citation.

2. source_chunk_id. A Kazakh chunk and its English translation share one
   source_chunk_id, so retrieval can surface whichever side matched and still
   place the passage in the context window only once.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

import yaml

FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
HEADING_RE = re.compile(r"^##\s+(.*?)\s*$", re.MULTILINE)

_SECTION_HEURISTICS: tuple[tuple[str, str], ...] = (
    (r"grad|баға|assessment|weight|percent", "assessment"),
    (r"attend|қатыс|absence", "attendance_policy"),
    (r"integrity|plagiar|misconduct|плагиат|этика|cheat", "integrity_policy"),
    (r"\bai\b|artificial intelligence|жасанды интеллект|llm|generative", "ai_policy"),
    (r"schedule|outline|calendar|week|жоспар|апта", "schedule"),
    (r"outcome|objective|clo|aim|мақсат", "learning_outcomes"),
    (r"read|textbook|resource|әдебиет|bibliograph", "readings"),
    (r"instructor|staff|contact|office|оқытушы", "staff_contact"),
    (r"descript|overview|summary|introduction|сипаттама", "course_description"),
    (r"prereq|credit|general", "course_facts"),
    (r"appeal|accommodation|learning needs|special", "student_support"),
    (r"exam|емтихан", "assessment"),
)


def infer_section_type(heading: str) -> str:
    h = heading.lower()
    for pattern, label in _SECTION_HEURISTICS:
        if re.search(pattern, h):
            return label
    return "other"


@dataclass
class Chunk:
    chunk_id: str
    source_chunk_id: str
    doc_id: str
    text: str
    embed_text: str
    # --- annotations -------------------------------------------------------
    title: str = ""
    course_code: str = ""
    course_name: str = ""
    school: str = ""
    term: str = ""
    language: str = "en"
    section_type: str = "other"
    section_heading: str = ""
    part: int = 0
    n_parts: int = 1
    week: Any = None
    instructors: list[str] = field(default_factory=list)
    doc_type: str = "syllabus"
    authority: str = "canonical"
    translation_of: str | None = None
    contains_llm_prompt: bool = False
    tags: list[str] = field(default_factory=list)
    source_file: str = ""
    last_updated: str | None = None
    word_count: int = 0

    def payload(self) -> dict:
        d = asdict(self)
        d.pop("embed_text")
        return d


def _pack_lines(lines: list[str], max_words: int, overlap_words: int) -> list[str]:
    """Greedy packing on line boundaries so table rows and list items stay
    intact, with a trailing-line overlap between consecutive windows."""
    windows: list[list[str]] = []
    cur: list[str] = []
    cur_words = 0
    for line in lines:
        lw = len(line.split())
        if cur and cur_words + lw > max_words:
            windows.append(cur)
            # build overlap tail from the end of the window just closed
            tail: list[str] = []
            tw = 0
            for prev in reversed(cur):
                pw = len(prev.split())
                if tw + pw > overlap_words:
                    break
                tail.insert(0, prev)
                tw += pw
            cur = list(tail)
            cur_words = tw
        cur.append(line)
        cur_words += lw
    if cur:
        windows.append(cur)
    return ["\n".join(w).strip() for w in windows if "\n".join(w).strip()]


def _hash(*parts: str) -> str:
    return hashlib.sha1("||".join(parts).encode("utf-8")).hexdigest()[:16]


def parse_document(path: Path) -> tuple[dict, list[tuple[str, str]]]:
    """Return (front_matter, [(heading, body), ...])."""
    text = path.read_text(encoding="utf-8")
    m = FRONT_MATTER_RE.match(text)
    if not m:
        raise ValueError(f"{path.name}: missing YAML front matter")
    meta = yaml.safe_load(m.group(1)) or {}
    body = text[m.end():]

    sections: list[tuple[str, str]] = []
    matches = list(HEADING_RE.finditer(body))
    if not matches:
        sections.append((meta.get("title", path.stem), body.strip()))
    else:
        preamble = body[: matches[0].start()].strip()
        if preamble:
            sections.append(("Overview", preamble))
        for i, mt in enumerate(matches):
            start = mt.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
            sections.append((mt.group(1).strip(), body[start:end].strip()))
    return meta, [(h, b) for h, b in sections if b]


def chunk_document(path: Path, chunk_words: int, overlap_words: int) -> list[Chunk]:
    meta, sections = parse_document(path)
    section_meta: dict[str, dict] = meta.get("section_meta") or {}
    doc_id = meta["doc_id"]
    chunks: list[Chunk] = []

    for heading, body in sections:
        smeta = section_meta.get(heading, {})
        stype = smeta.get("section_type") or infer_section_type(heading)
        lines = [ln.rstrip() for ln in body.splitlines() if ln.strip()]
        windows = _pack_lines(lines, chunk_words, overlap_words)
        for pi, window in enumerate(windows):
            # Stable id for the *content position*, shared with translations.
            base = meta.get("translation_of") or doc_id
            source_chunk_id = _hash(base, smeta.get("aligns_with", heading), str(pi))
            chunk_id = f"{doc_id}::{_hash(heading, str(pi))}"
            header_bits = [
                f"Course: {meta.get('course_code','')} - {meta.get('course_name','')}".strip(" -"),
                f"Term: {meta.get('term','')}" if meta.get("term") else "",
                f"Document: {meta.get('title','')}",
                f"Section: {heading}",
            ]
            header = "\n".join(b for b in header_bits if b)
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    source_chunk_id=source_chunk_id,
                    doc_id=doc_id,
                    text=window,
                    embed_text=f"{header}\n\n{window}",
                    title=meta.get("title", ""),
                    course_code=meta.get("course_code", ""),
                    course_name=meta.get("course_name", ""),
                    school=meta.get("school", ""),
                    term=meta.get("term", ""),
                    language=meta.get("language", "en"),
                    section_type=stype,
                    section_heading=heading,
                    part=pi,
                    n_parts=len(windows),
                    week=smeta.get("week"),
                    instructors=meta.get("instructors", []) or [],
                    doc_type=meta.get("doc_type", "syllabus"),
                    authority=meta.get("authority", "canonical"),
                    translation_of=meta.get("translation_of"),
                    contains_llm_prompt=bool(
                        smeta.get("contains_llm_prompt", meta.get("contains_llm_prompt", False))
                    ),
                    tags=sorted(set((meta.get("tags") or []) + (smeta.get("tags") or []))),
                    source_file=meta.get("source_file", path.name),
                    last_updated=str(meta.get("last_updated")) if meta.get("last_updated") else None,
                    word_count=len(window.split()),
                )
            )
    return chunks


def load_corpus(raw_dir: Path, chunk_words: int, overlap_words: int) -> list[Chunk]:
    out: list[Chunk] = []
    for path in sorted(raw_dir.glob("*.md")):
        out.extend(chunk_document(path, chunk_words, overlap_words))
    return out
