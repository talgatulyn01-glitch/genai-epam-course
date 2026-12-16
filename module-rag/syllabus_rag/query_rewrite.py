"""Query rewriting + per-course decomposition (QUERY_REWRITE=multi).

Enhancement added in iteration 2 (REPORT.md section 11). The baseline showed
that typos, chat noise and cross-course questions are where retrieval loses
evidence: a corrupted or padded query shifts both the BM25 terms and the
embedding, and a course-less question ("Who are my instructors?") is answered
from generic overview chunks instead of each course's own section.

One extra LLM call turns the student's question into 1-4 clean search queries:
spelling fixed, chit-chat dropped, course names mapped to course codes (which
also triggers the existing single-course filter in Retriever.detect_course),
and one query per course when the question spans or does not name a course.
Retrieval then runs the ORIGINAL question plus every rewritten query and fuses
the ranked lists with Reciprocal Rank Fusion before the unchanged
post-processing (translation collapse, per-doc cap, backfill). Keeping the
original query in the fusion is the safety net: a bad rewrite can add noise
but cannot remove what the baseline would have found. Generation still sees
the student's original wording.
"""
from __future__ import annotations

import json
import re

from .llm import LLMClient

REWRITE_SYSTEM = """You turn a student's question into search queries for a search engine over the student's four course syllabuses:
- CSCI 408 Senior Project I (capstone, senior project, computer science)
- PHYS 421 Parallel Computing (physics, OpenMP, MPI, CUDA)
- PLS 120 Introduction to Political Theory (political theory, political science)
- KAZ 378 Kazakh Cinema (Қазақ киносы; this syllabus is written in Kazakh)

Rules:
- Fix spelling mistakes and drop chit-chat, greetings and filler words. Keep every specific term the student used.
- Replace a course name or nickname with its code (e.g. "Kazakh cinema" -> "KAZ 378").
- If the question is about one course, return ONE query that names that course code.
- If the question names no course, or asks about several or all courses, and the answer could differ per course, return one query per relevant course (up to 4), each naming its course code.
- For a question written in Kazakh, return the Kazakh query and also an English translation of it.
- EVERY query must contain the full topic of the question (the thing being asked about) plus at most one course code. A query that is only a course code is useless.
- Never answer the question.

Examples (topics chosen to be unrelated to any evaluation question):
Q: "can i bring my laptp to clas?"
{"queries": ["CSCI 408 laptop allowed in class", "PHYS 421 laptop allowed in class", "PLS 120 laptop allowed in class", "KAZ 378 laptop allowed in class"]}
Q: "wat topic is covered in week 3 of kazakh cinema"
{"queries": ["KAZ 378 week 3 topic"]}

Return JSON only: {"queries": ["...", "..."]}"""

_JSON = re.compile(r"\{.*\}", re.DOTALL)


def rewrite_queries(llm: LLMClient, question: str, max_queries: int = 4) -> list[str]:
    """Return up to max_queries rewritten queries; [] if the LLM output is unusable."""
    try:
        raw = llm.chat([{"role": "system", "content": REWRITE_SYSTEM},
                        {"role": "user", "content": question}])
        m = _JSON.search(raw or "")
        data = json.loads(m.group(0)) if m else {}
        qs = [str(q).strip() for q in data.get("queries", []) if str(q).strip()]
    except Exception:  # a failed rewrite must never break retrieval
        return []
    seen, out = set(), []
    for q in qs:
        if q.lower() not in seen and q.lower() != question.strip().lower():
            seen.add(q.lower())
            out.append(q)
    return out[:max_queries]
