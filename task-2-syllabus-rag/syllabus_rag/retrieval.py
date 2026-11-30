"""Query -> embedding -> hybrid vector search -> post-processed context set."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any

from .config import Settings, settings as default_settings
from .embeddings import Embedder
from .textutil import bm25_query_vector
from .vectordb import QdrantStore

COURSE_CODE_RE = re.compile(r"\b([A-Za-z]{3,4})\s*[- ]?\s*(\d{3})\b")


@dataclass
class Retrieved:
    rank: int
    score: float
    text: str
    payload: dict[str, Any]
    matched_languages: list[str]

    @property
    def label(self) -> str:
        p = self.payload
        bits = [p.get("course_code") or p.get("doc_id", "")]
        if p.get("section_heading"):
            bits.append(p["section_heading"])
        if p.get("n_parts", 1) > 1:
            bits.append(f"part {p.get('part', 0) + 1}/{p['n_parts']}")
        return " / ".join(b for b in bits if b)


@dataclass
class RetrievalResult:
    query: str
    chunks: list[Retrieved]
    filters_used: dict[str, Any]
    candidates_seen: int
    embed_ms: float
    search_ms: float
    dense_top_score: float = 0.0   # real cosine, usable as a confidence gate


class Retriever:
    def __init__(self, store: QdrantStore, embedder: Embedder, cfg: Settings | None = None):
        self.store = store
        self.embedder = embedder
        self.cfg = cfg or default_settings
        self._known_codes: set[str] | None = None

    # ------------------------------------------------------------- course hint
    def known_course_codes(self) -> set[str]:
        if self._known_codes is None:
            codes = self.store.facets().get("course_code", [])
            self._known_codes = {c.replace(" ", "").upper() for c in codes if c}
        return self._known_codes

    def detect_course(self, query: str) -> str | None:
        """Hard-filter by course only when the query names exactly one known
        course code. Zero or several mentions -> search the whole corpus, so
        cross-course questions still work."""
        found: set[str] = set()
        for dept, num in COURSE_CODE_RE.findall(query):
            cand = f"{dept}{num}".upper()
            if cand in self.known_course_codes():
                found.add(cand)
        if len(found) != 1:
            return None
        return self.canonical_course(found.pop())

    def canonical_course(self, code: str) -> str | None:
        """Map any spelling ("KAZ378", "kaz 378") to the stored form ("KAZ 378")."""
        target = code.replace(" ", "").upper()
        for stored in self.store.facets().get("course_code", []):
            if stored and stored.replace(" ", "").upper() == target:
                return stored
        return None

    # ---------------------------------------------------------------- retrieve
    def retrieve(
        self,
        query: str,
        filters: dict[str, Any] | None = None,
        top_k: int | None = None,
        hybrid: bool | None = None,
        auto_course_filter: bool = True,
    ) -> RetrievalResult:
        cfg = self.cfg
        top_k = top_k or cfg.top_k
        hybrid = cfg.hybrid if hybrid is None else hybrid
        filters = dict(filters or {})

        # An explicit filter may be typed without the space (--course KAZ378);
        # match it to the stored code instead of silently returning nothing.
        if isinstance(filters.get("course_code"), str):
            filters["course_code"] = (
                self.canonical_course(filters["course_code"]) or filters["course_code"]
            )

        if auto_course_filter and "course_code" not in filters:
            hinted = self.detect_course(query)
            if hinted:
                filters["course_code"] = hinted

        t0 = time.perf_counter()
        qvec = self.embedder.embed_query(query)
        t1 = time.perf_counter()
        sparse = bm25_query_vector(query) if hybrid else None
        points = self.store.search(
            dense_vector=qvec,
            sparse_vector=sparse,
            limit=cfg.candidate_k,
            filters=filters or None,
            hybrid=hybrid,
        )
        t2 = time.perf_counter()

        # One extra dense-only probe gives a similarity we can threshold even
        # when the main query was fused (RRF scores are ranks, not distances).
        # Always probe in hybrid mode: the fused score is a rank, so a real
        # similarity has to be recovered separately. oos_gate decides whether
        # the pipeline *acts* on it; the evaluator reads it either way to
        # calibrate the floor.
        if hybrid:
            probe = self.store.search(
                dense_vector=qvec, sparse_vector=None, limit=1,
                filters=filters or None, hybrid=False,
            )
            dense_top = float(probe[0].score) if probe else 0.0
        else:
            dense_top = float(points[0].score) if points else 0.0

        chunks = self._postprocess(points, top_k)
        return RetrievalResult(
            query=query,
            chunks=chunks,
            filters_used=filters,
            candidates_seen=len(points),
            embed_ms=(t1 - t0) * 1000,
            search_ms=(t2 - t1) * 1000,
            dense_top_score=dense_top,
        )

    def _postprocess(self, points, top_k: int) -> list[Retrieved]:
        """Collapse translation pairs, cap per document, then truncate.

        A Kazakh passage and its English translation share source_chunk_id, so
        only the better-scoring side reaches the context window - the other is
        recorded in matched_languages instead of eating a slot.
        """
        cfg = self.cfg
        best_by_source: dict[str, Any] = {}
        langs_by_source: dict[str, list[str]] = {}

        for p in points:
            payload = p.payload or {}
            key = payload.get("source_chunk_id") or str(p.id)
            lang = payload.get("language", "en")
            langs_by_source.setdefault(key, [])
            if lang not in langs_by_source[key]:
                langs_by_source[key].append(lang)
            prev = best_by_source.get(key)
            if prev is None or p.score > prev.score:
                best_by_source[key] = p

        ordered = sorted(best_by_source.values(), key=lambda p: p.score, reverse=True)

        eligible = [p for p in ordered if p.score >= cfg.min_score]

        def make(p) -> Retrieved:
            payload = p.payload or {}
            key = payload.get("source_chunk_id") or str(p.id)
            return Retrieved(
                rank=0,
                score=float(p.score),
                text=payload.get("text", ""),
                payload=payload,
                matched_languages=langs_by_source.get(key, []),
            )

        # Pass 1: diversity. At most max_chunks_per_doc from any one document,
        # so a cross-course question ("which courses allow AI?") cannot have
        # its context window filled by a single syllabus.
        chosen: list = []
        taken: set = set()
        per_doc: dict[str, int] = {}
        for p in eligible:
            payload = p.payload or {}
            doc_key = payload.get("translation_of") or payload.get("doc_id", "?")
            if per_doc.get(doc_key, 0) >= cfg.max_chunks_per_doc:
                continue
            per_doc[doc_key] = per_doc.get(doc_key, 0) + 1
            chosen.append(p)
            taken.add(p.id)
            if len(chosen) >= top_k:
                break

        # Pass 2: backfill. A question about one course should still get a full
        # context window, so once diversity is satisfied the remaining slots go
        # to the next best candidates regardless of the cap.
        if len(chosen) < top_k:
            for p in eligible:
                if p.id in taken:
                    continue
                chosen.append(p)
                taken.add(p.id)
                if len(chosen) >= top_k:
                    break

        out = [make(p) for p in chosen]
        for i, item in enumerate(out, start=1):
            item.rank = i
        return out
