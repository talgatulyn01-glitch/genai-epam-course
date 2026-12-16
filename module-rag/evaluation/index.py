"""Evaluation index: embedded Qdrant collections, one per chunking setting.

The harness never touches the production collection or data/index_report.json.
It reuses the production ingestion pieces (chunking.load_corpus,
ingest.build_sparse, QdrantStore.upsert) so the indexed points are built exactly
as `cli ingest` builds them, only into `.qdrant_eval/` under a name that encodes
embedder + chunking, e.g. `eval_openai-text-embedding-3-small_1536_cw170o40`.
"""
from __future__ import annotations

import copy
import re
import threading
import time
from typing import Sequence

from syllabus_rag.chunking import load_corpus
from syllabus_rag.config import Settings
from syllabus_rag.embeddings import Embedder
from syllabus_rag.ingest import build_sparse
from syllabus_rag.vectordb import QdrantStore

from .cache import DiskCache, key


class CachingEmbedder(Embedder):
    """Wraps an embedder with a disk cache.

    Documents: served from cache when present (cheap, bit-identical re-indexing).
    Queries: the live API is *always* called, so measured latency is real, but
    the cached vector (if any) is what gets returned - retrieval is therefore
    bit-for-bit reproducible across runs.
    """

    def __init__(self, inner: Embedder, live_queries: bool = True):
        self.inner = inner
        self.name = inner.name
        self.dim = inner.dim
        self.live_queries = live_queries
        self.cache = DiskCache(f"emb_{re.sub(r'[^A-Za-z0-9_.-]', '_', inner.name)}_{inner.dim}")

    def _k(self, text: str) -> str:
        return key(self.name, self.dim, text)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        out: list[list[float] | None] = [self.cache.get(self._k(t)) for t in texts]
        missing = [i for i, v in enumerate(out) if v is None]
        if missing:
            vecs = self.inner.embed_documents([texts[i] for i in missing])
            for i, v in zip(missing, vecs):
                self.cache.put(self._k(texts[i]), v)
                out[i] = v
        return out  # type: ignore[return-value]

    def embed_queries(self, texts: Sequence[str]) -> list[list[float]]:
        """Batched live call (real latency), cached vectors returned when present."""
        live = self.inner.embed_queries(texts)
        out = []
        for t, v in zip(texts, live):
            cached = self.cache.get(self._k(t))
            if cached is None:
                self.cache.put(self._k(t), v)
                cached = v
            out.append(cached)
        return out

    def embed_query(self, text: str) -> list[float]:
        cached = self.cache.get(self._k(text))
        if cached is not None and not self.live_queries:
            return cached
        live = self.inner.embed_query(text)
        if cached is not None:
            return cached
        self.cache.put(self._k(text), live)
        return live


class LockedStore:
    """Serialises access to embedded Qdrant, which is not built for concurrent
    use from several threads. Searches take a few ms, so under the load test
    the lock is negligible next to embedding + LLM network time; REPORT.md
    notes it as a threat to validity."""

    def __init__(self, store: QdrantStore, lock: threading.Lock):
        self._store = store
        self._lock = lock

    def search(self, *a, **kw):
        with self._lock:
            return self._store.search(*a, **kw)

    def facets(self):
        with self._lock:
            return self._store.facets()

    def count(self):
        with self._lock:
            return self._store.count()

    def __getattr__(self, name):
        return getattr(self._store, name)


def collection_name(embedder: Embedder, chunk_words: int, overlap: int) -> str:
    slug = re.sub(r"[^A-Za-z0-9-]", "-", embedder.name)
    return f"eval_{slug}_{embedder.dim}_cw{chunk_words}o{overlap}"


class EvalIndex:
    def __init__(self, cfg: Settings, embedder: CachingEmbedder):
        self.cfg = cfg
        self.embedder = embedder
        self.base = QdrantStore(cfg)  # one client per storage folder (exclusive lock)
        self.lock = threading.Lock()

    def store(self, chunk_words: int, overlap: int, verbose: bool = True) -> LockedStore:
        name = collection_name(self.embedder, chunk_words, overlap)
        chunks = load_corpus(self.cfg.raw_dir, chunk_words, overlap)
        s = copy.copy(self.base)
        s.collection = name
        if s.count() == len(chunks):
            if verbose:
                print(f"  index {name}: reusing {len(chunks)} points")
            return LockedStore(s, self.lock)
        if s.client.collection_exists(name):
            s.client.delete_collection(name)
        t0 = time.perf_counter()
        dense = self.embedder.embed_documents([c.embed_text for c in chunks])
        sparse = build_sparse(chunks)
        s.ensure_collection(dim=self.embedder.dim)
        s.upsert(chunks, dense, sparse)
        if verbose:
            print(f"  index {name}: built {s.count()} points in {time.perf_counter() - t0:.1f}s")
        return LockedStore(s, self.lock)
