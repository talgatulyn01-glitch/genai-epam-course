"""Central configuration, loaded from .env / environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _b(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _i(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _f(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


@dataclass
class Settings:
    # --- paths -------------------------------------------------------------
    root: Path = ROOT
    source_dir: Path = field(default_factory=lambda: ROOT / "data" / "source")
    annotations_dir: Path = field(default_factory=lambda: ROOT / "data" / "annotations")
    raw_dir: Path = field(default_factory=lambda: ROOT / "data" / "raw")
    eval_dir: Path = field(default_factory=lambda: ROOT / "data" / "eval")

    # --- vector db ---------------------------------------------------------
    qdrant_mode: str = field(default_factory=lambda: os.getenv("QDRANT_MODE", "docker"))
    qdrant_url: str = field(default_factory=lambda: os.getenv("QDRANT_URL", "http://localhost:6333"))
    qdrant_api_key: str | None = field(
        default_factory=lambda: os.getenv("QDRANT_API_KEY") or None
    )
    qdrant_path: str = field(default_factory=lambda: os.getenv("QDRANT_PATH", ".qdrant_local"))
    collection: str = field(default_factory=lambda: os.getenv("QDRANT_COLLECTION", "syllabus_kb"))
    # --- embeddings --------------------------------------------------------
    embeddings_provider: str = field(default_factory=lambda: os.getenv("EMBEDDINGS_PROVIDER", "openai"))
    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"))
    embedding_dim: int = field(default_factory=lambda: _i("EMBEDDING_DIM", 1536))
    embedding_batch: int = field(default_factory=lambda: _i("EMBEDDING_BATCH", 64))
    # Max input texts embedded per minute (0 = unlimited). Gemini's free tier
    # allows 100/min and counts each text in a batch separately.
    embedding_rpm: int = field(default_factory=lambda: _i("EMBEDDING_RPM", 0))
    # Whether to send the OpenAI `dimensions` parameter (Matryoshka shortening).
    # "auto" sends it only for the text-embedding-3 family. Gemini's
    # gemini-embedding-001 also supports it but is not detected by name, so set
    # this to "true" there to get a 768/1536/3072 vector of your choosing.
    embedding_send_dimensions: str = field(default_factory=lambda: os.getenv("EMBEDDING_SEND_DIMENSIONS", "auto"))
    openai_api_key: str | None = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY") or None
    )
    openai_base_url: str | None = field(
        default_factory=lambda: os.getenv("OPENAI_BASE_URL") or None
    )

    # --- llm ---------------------------------------------------------------
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "openai"))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o-mini"))
    llm_temperature: float = field(default_factory=lambda: _f("LLM_TEMPERATURE", 0.1))
    # Seconds per chat request before giving up (SDK default is 600).
    llm_timeout: float = field(default_factory=lambda: _f("LLM_TIMEOUT", 60.0))
    llm_max_tokens: int = field(default_factory=lambda: _i("LLM_MAX_TOKENS", 900))
    # Optional sampling seed sent with every chat request. Unset by default
    # (production behaviour unchanged); the evaluation harness sets it.
    llm_seed: int | None = field(
        default_factory=lambda: int(os.environ["LLM_SEED"]) if os.getenv("LLM_SEED") else None
    )
    dial_api_key: str | None = field(
        default_factory=lambda: os.getenv("DIAL_API_KEY") or None
    )
    dial_base_url: str = field(default_factory=lambda: os.getenv("DIAL_BASE_URL", "https://ai-proxy.lab.epam.com"))
    dial_api_version: str = field(default_factory=lambda: os.getenv("DIAL_API_VERSION", "2024-02-01"))
    # --- retrieval ---------------------------------------------------------
    top_k: int = field(default_factory=lambda: _i("TOP_K", 8))
    candidate_k: int = field(default_factory=lambda: _i("CANDIDATE_K", 24))
    min_score: float = field(default_factory=lambda: _f("MIN_SCORE", 0.0))
    max_chunks_per_doc: int = field(default_factory=lambda: _i("MAX_CHUNKS_PER_DOC", 2))
    hybrid: bool = field(default_factory=lambda: _b("HYBRID", True))
    # Reciprocal Rank Fusion returns a rank-based score, not a similarity, so
    # it cannot be thresholded to detect an out-of-scope question. The gate
    # runs one extra dense-only probe (the query vector is already computed) to
    # recover a real cosine score, and refuses below the floor.
    #
    # OFF by default, deliberately. Measured on this corpus with the offline
    # hashing embedder, in-scope scores span 0.05-0.43 while out-of-scope
    # scores land at 0.18-0.31 - fully overlapping, so any floor either refuses
    # real questions or admits junk. Calibrate per embedding model: run
    # `cli eval`, read dense_in_scope_min and dense_oos_max, and only enable
    # the gate when `separation` is positive.
    oos_gate: bool = field(default_factory=lambda: _b("OOS_GATE", False))
    min_dense_score: float = field(default_factory=lambda: _f("MIN_DENSE_SCORE", 0.0))
    chunk_words: int = field(default_factory=lambda: _i("CHUNK_WORDS", 170))
    chunk_overlap_words: int = field(default_factory=lambda: _i("CHUNK_OVERLAP_WORDS", 40))
    fence_context: bool = field(default_factory=lambda: _b("FENCE_CONTEXT", True))
    # --- enhancements (REPORT.md); defaults keep the original behaviour ------
    # "default" | "strict": strict appends per-course coverage, no-inference
    # and conflict-reporting rules to the system prompt (rag.STRICT_RULES).
    prompt_variant: str = field(default_factory=lambda: os.getenv("PROMPT_VARIANT", "default"))
    # "off" | "multi": multi adds one LLM call that rewrites the question into
    # 1-4 clean, per-course search queries; their result lists are fused with
    # the original query's by RRF (syllabus_rag/query_rewrite.py).
    query_rewrite: str = field(default_factory=lambda: os.getenv("QUERY_REWRITE", "off"))
    # RRF weight of the ORIGINAL query's result list when QUERY_REWRITE=multi
    # (rewritten queries weigh 1.0 each). 1.0 = plain RRF.
    rewrite_original_weight: float = field(default_factory=lambda: _f("REWRITE_ORIGINAL_WEIGHT", 1.0))
    # --- derived -----------------------------------------------------------
    @property
    def embeddings_offline(self) -> bool:
        return self.embeddings_provider == "hashing"

    def describe(self) -> dict:
        return {
            "vector_db": f"qdrant[{self.qdrant_mode}] -> "
                         f"{self.qdrant_url if self.qdrant_mode == 'docker' else self.qdrant_path}",
            "collection": self.collection,
            "embeddings": f"{self.embeddings_provider}:{self.embedding_model} (dim={self.embedding_dim})",
            "llm": f"{self.llm_provider}:{self.llm_model}",
            "retrieval": f"top_k={self.top_k} candidates={self.candidate_k} "
                         f"hybrid={self.hybrid} per_doc_cap={self.max_chunks_per_doc}",
            "context_fencing": self.fence_context,
        }


settings = Settings()
