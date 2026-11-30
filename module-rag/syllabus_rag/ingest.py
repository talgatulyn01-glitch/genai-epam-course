"""Dataset -> embeddings -> Qdrant. Project requirement #5 (script automation)."""
from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

from .chunking import Chunk, load_corpus
from .config import Settings, settings as default_settings
from .embeddings import get_embedder
from .textutil import bm25_document_vector, tokenize
from .vectordb import QdrantStore


def build_sparse(chunks: list[Chunk]) -> list[dict[int, float]]:
    """BM25 document vectors need the corpus average document length, so this
    runs once over the whole chunk set before upserting."""
    lengths = [max(1, len(tokenize(c.embed_text))) for c in chunks]
    avg = sum(lengths) / len(lengths) if lengths else 1.0
    return [bm25_document_vector(c.embed_text, avg) for c in chunks]


def ingest(cfg: Settings | None = None, recreate: bool = True, verbose: bool = True) -> dict:
    cfg = cfg or default_settings
    t_start = time.perf_counter()

    chunks = load_corpus(cfg.raw_dir, cfg.chunk_words, cfg.chunk_overlap_words)
    if not chunks:
        raise SystemExit(
            f"No .md files in {cfg.raw_dir}. Run `python -m scripts.convert_sources` first."
        )

    embedder = get_embedder(cfg)
    if verbose:
        print(f"[1/4] corpus       : {len(chunks)} chunks from "
              f"{len(set(c.doc_id for c in chunks))} documents")
        print(f"[2/4] embeddings   : {embedder.name} (dim={embedder.dim})")

    t0 = time.perf_counter()
    dense = embedder.embed_documents([c.embed_text for c in chunks])
    embed_s = time.perf_counter() - t0

    sparse = build_sparse(chunks)

    store = QdrantStore(cfg, fresh=recreate)
    store.ensure_collection(dim=embedder.dim, recreate=recreate)
    if verbose:
        print(f"[3/4] vector store : qdrant @ {store.location} "
              f"collection={store.collection} (recreate={recreate})")

    t0 = time.perf_counter()
    n = store.upsert(chunks, dense, sparse)
    upsert_s = time.perf_counter() - t0

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "documents": sorted(set(c.doc_id for c in chunks)),
        "chunks": n,
        "points_in_collection": store.count(),
        "embedder": embedder.name,
        "embedding_dim": embedder.dim,
        "hybrid_sparse_vectors": sum(1 for s in sparse if s),
        "by_course": dict(Counter(c.course_code or "-" for c in chunks)),
        "by_language": dict(Counter(c.language for c in chunks)),
        "by_section_type": dict(Counter(c.section_type for c in chunks)),
        "by_doc_type": dict(Counter(c.doc_type for c in chunks)),
        "chunks_flagged_llm_prompt": sum(1 for c in chunks if c.contains_llm_prompt),
        "words": {
            "total": sum(c.word_count for c in chunks),
            "mean_per_chunk": round(sum(c.word_count for c in chunks) / len(chunks), 1),
            "min": min(c.word_count for c in chunks),
            "max": max(c.word_count for c in chunks),
        },
        "timing_seconds": {
            "embedding": round(embed_s, 2),
            "upsert": round(upsert_s, 2),
            "total": round(time.perf_counter() - t_start, 2),
        },
    }
    out = cfg.root / "data" / "index_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    if verbose:
        print(f"[4/4] done         : {n} points upserted, "
              f"{report['points_in_collection']} in collection")
        print(f"      report       : {out.relative_to(cfg.root)}")
    return report
