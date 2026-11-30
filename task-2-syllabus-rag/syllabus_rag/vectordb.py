"""Qdrant storage + vector search.

The collection carries two vectors per point:
  dense  - the embedding model's output (cosine)
  lex    - a BM25 sparse vector with Qdrant's IDF modifier

Queries fan out to both arms and Qdrant fuses the two ranked lists server-side
with Reciprocal Rank Fusion. The lexical arm matters here because part of the
corpus is Kazakh, where dense retrieval is weakest.

Two run modes, same code path:
  QDRANT_MODE=docker -> the container from docker-compose.yml (default)
  QDRANT_MODE=local  -> embedded Qdrant on disk, for offline runs / CI
"""
from __future__ import annotations

import shutil
import uuid
from typing import Any, Sequence

from qdrant_client import QdrantClient, models

from .chunking import Chunk
from .config import Settings, settings as default_settings

DENSE = "dense"
LEX = "lex"
_NAMESPACE = uuid.UUID("1b4d2a54-6c0e-4b8f-9a1b-5f1e2d3c4b5a")

FILTERABLE = ("doc_id", "course_code", "section_type", "language", "authority", "doc_type")


def point_id(chunk_id: str) -> str:
    return str(uuid.uuid5(_NAMESPACE, chunk_id))


class QdrantStore:
    def __init__(self, cfg: Settings | None = None, fresh: bool = False):
        self.cfg = cfg or default_settings
        if self.cfg.qdrant_mode == "local":
            root = self.cfg.root / self.cfg.qdrant_path
            if fresh:
                # Embedded mode on Windows: delete_collection cannot remove
                # storage.sqlite while the client holds it open, so old points
                # (at the old vector size) get reloaded into the "new"
                # collection. Remove the files before the client opens them.
                shutil.rmtree(root / "collection" / self.cfg.collection, ignore_errors=True)
            self.client = QdrantClient(path=str(root))
            self.location = f"local:{self.cfg.qdrant_path}"
            self._server = False
        else:
            self.client = QdrantClient(
                url=self.cfg.qdrant_url, api_key=self.cfg.qdrant_api_key, timeout=60
            )
            self.location = self.cfg.qdrant_url
            self._server = True
        self.collection = self.cfg.collection

    # ------------------------------------------------------------------ setup
    def ensure_collection(self, dim: int, recreate: bool = False) -> None:
        exists = self.client.collection_exists(self.collection)
        if exists and recreate:
            self.client.delete_collection(self.collection)
            exists = False
        if not exists:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config={DENSE: models.VectorParams(size=dim, distance=models.Distance.COSINE)},
                sparse_vectors_config={LEX: models.SparseVectorParams(modifier=models.Modifier.IDF)},
            )
            self._create_indexes()

    def _create_indexes(self) -> None:
        # Payload indexes are a no-op in embedded mode; filters still work.
        if not self._server:
            return
        for field in FILTERABLE:
            try:
                self.client.create_payload_index(
                    self.collection, field, field_schema=models.PayloadSchemaType.KEYWORD
                )
            except Exception:
                pass
        try:
            self.client.create_payload_index(
                self.collection,
                "text",
                field_schema=models.TextIndexParams(
                    type="text",
                    tokenizer=models.TokenizerType.MULTILINGUAL,
                    min_token_len=2,
                    lowercase=True,
                ),
            )
        except Exception:
            pass

    # ----------------------------------------------------------------- upsert
    def upsert(
        self,
        chunks: Sequence[Chunk],
        dense_vectors: Sequence[Sequence[float]],
        sparse_vectors: Sequence[dict[int, float]],
        batch_size: int = 128,
    ) -> int:
        points: list[models.PointStruct] = []
        for chunk, dv, sv in zip(chunks, dense_vectors, sparse_vectors):
            vectors: dict[str, Any] = {DENSE: list(dv)}
            if sv:
                vectors[LEX] = models.SparseVector(
                    indices=list(sv.keys()), values=[float(v) for v in sv.values()]
                )
            points.append(
                models.PointStruct(
                    id=point_id(chunk.chunk_id), vector=vectors, payload=chunk.payload()
                )
            )
        for i in range(0, len(points), batch_size):
            self.client.upsert(self.collection, points=points[i : i + batch_size], wait=True)
        return len(points)

    # ----------------------------------------------------------------- search
    @staticmethod
    def build_filter(filters: dict[str, Any] | None) -> models.Filter | None:
        if not filters:
            return None
        must: list[models.Condition] = []
        for key, value in filters.items():
            if value in (None, "", [], ()):
                continue
            if isinstance(value, (list, tuple, set)):
                must.append(
                    models.FieldCondition(key=key, match=models.MatchAny(any=list(value)))
                )
            else:
                must.append(models.FieldCondition(key=key, match=models.MatchValue(value=value)))
        return models.Filter(must=must) if must else None

    def search(
        self,
        dense_vector: Sequence[float],
        sparse_vector: dict[int, float] | None = None,
        limit: int = 24,
        filters: dict[str, Any] | None = None,
        hybrid: bool = True,
    ) -> list[models.ScoredPoint]:
        qfilter = self.build_filter(filters)
        use_hybrid = bool(hybrid and sparse_vector)

        if use_hybrid:
            prefetch = [
                models.Prefetch(
                    query=list(dense_vector), using=DENSE, limit=limit, filter=qfilter
                ),
                models.Prefetch(
                    query=models.SparseVector(
                        indices=list(sparse_vector.keys()),
                        values=[float(v) for v in sparse_vector.values()],
                    ),
                    using=LEX,
                    limit=limit,
                    filter=qfilter,
                ),
            ]
            result = self.client.query_points(
                self.collection,
                prefetch=prefetch,
                query=models.FusionQuery(fusion=models.Fusion.RRF),
                limit=limit,
                with_payload=True,
            )
        else:
            result = self.client.query_points(
                self.collection,
                query=list(dense_vector),
                using=DENSE,
                query_filter=qfilter,
                limit=limit,
                with_payload=True,
            )
        return list(result.points)

    # ------------------------------------------------------------------- info
    def count(self) -> int:
        if not self.client.collection_exists(self.collection):
            return 0
        return self.client.count(self.collection, exact=True).count

    def facets(self) -> dict[str, list[str]]:
        """Distinct values of the filterable fields, read by the UI sidebar."""
        out: dict[str, set[str]] = {f: set() for f in ("course_code", "section_type", "language")}
        if not self.client.collection_exists(self.collection):
            return {k: [] for k in out}
        offset = None
        while True:
            records, offset = self.client.scroll(
                self.collection, limit=256, offset=offset, with_payload=True, with_vectors=False
            )
            for rec in records:
                for key in out:
                    val = (rec.payload or {}).get(key)
                    if val:
                        out[key].add(str(val))
            if offset is None:
                break
        return {k: sorted(v) for k, v in out.items()}
