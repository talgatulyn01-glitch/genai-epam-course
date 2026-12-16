"""Embeddings client. One interface, three interchangeable backends.

  openai   text-embedding-3-small / -large (also any OpenAI-compatible base URL)
  dial     the same models hosted behind an EPAM DIAL deployment
  hashing  deterministic offline lexical embedder - no key, no network

`hashing` exists so the whole system is runnable and gradable with zero
credentials. It is a lexical stand-in, not a semantic model; PROJECT.md says so
plainly and the evaluation reports both backends separately.
"""
from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

from .config import Settings, settings as default_settings
from .textutil import hashed_vector


# Longest server-requested wait worth sleeping through. Per-minute quotas ask
# for under a minute; anything longer is a daily quota and should fail fast.
MAX_QUOTA_WAIT_S = 120.0


class Embedder:
    name: str = "base"
    dim: int = 0

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        raise NotImplementedError

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]

    def embed_queries(self, texts: Sequence[str]) -> list[list[float]]:
        """Several queries at once (used by QUERY_REWRITE=multi). Backends that
        batch override this so N queries cost one round trip, not N."""
        return [self.embed_query(t) for t in texts]


class HashingEmbedder(Embedder):
    """Signed feature hashing over word unigrams + character 4-grams."""

    def __init__(self, dim: int = 512):
        self.dim = dim
        self.name = f"hashing-{dim}d"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [hashed_vector(t, self.dim) for t in texts]


class OpenAICompatibleEmbedder(Embedder):
    """Works against api.openai.com, EPAM DIAL, or any compatible gateway."""

    def __init__(self, cfg: Settings):
        from openai import OpenAI  # imported lazily: offline mode needs no SDK

        self.cfg = cfg
        self.model = cfg.embedding_model
        self.dim = cfg.embedding_dim
        self.batch = max(1, cfg.embedding_batch)

        if cfg.embeddings_provider == "dial":
            if not cfg.dial_api_key:
                raise RuntimeError("EMBEDDINGS_PROVIDER=dial but DIAL_API_KEY is empty")
            base = f"{cfg.dial_base_url.rstrip('/')}/openai/deployments/{self.model}"
            self.client = OpenAI(
                api_key=cfg.dial_api_key,
                base_url=base,
                default_headers={"Api-Key": cfg.dial_api_key},
                default_query={"api-version": cfg.dial_api_version},
                max_retries=3,
            )
            self.name = f"dial:{self.model}"
        else:
            if not cfg.openai_api_key:
                raise RuntimeError("EMBEDDINGS_PROVIDER=openai but OPENAI_API_KEY is empty")
            self.client = OpenAI(
                api_key=cfg.openai_api_key,
                # Never None: the SDK would then read OPENAI_BASE_URL itself, and an empty
                # value in .env becomes base_url "" ("missing protocol" error).
                base_url=cfg.openai_base_url or "https://api.openai.com/v1",
                max_retries=3,
            )
            self.name = f"openai:{self.model}"

        # Matryoshka dimension shortening. Auto-detected for OpenAI's v3
        # family; override for other providers that support it (Gemini's
        # gemini-embedding-001) or to suppress it for ones that do not.
        flag = cfg.embedding_send_dimensions.strip().lower()
        if flag in {"true", "1", "yes", "on"}:
            self._supports_dims = True
        elif flag in {"false", "0", "no", "off"}:
            self._supports_dims = False
        else:
            self._supports_dims = "text-embedding-3" in self.model

    def _create(self, batch: list[str]) -> list[list[float]]:
        kwargs: dict = {"model": self.model, "input": batch}
        if self._supports_dims:
            kwargs["dimensions"] = self.dim
        last_err: Exception | None = None
        for attempt in range(6):
            try:
                resp = self.client.embeddings.create(**kwargs)
                return [d.embedding for d in resp.data]
            except Exception as exc:  # transient 429/5xx
                last_err = exc
                wait = _retry_after_seconds(exc)
                if wait is not None and wait > MAX_QUOTA_WAIT_S:
                    # A daily quota, not a per-minute one: retrying is pointless.
                    raise RuntimeError(
                        f"embedding quota exhausted; the provider says retry in "
                        f"{wait / 3600:.1f} h. Free-tier daily limits reset at "
                        f"midnight Pacific time. Details: {exc}"
                    ) from exc
                if wait is None:
                    wait = 1.5 * (2**attempt)
                else:
                    # Quota windows are per minute: honour the server's hint.
                    print(f"      rate limited - waiting {wait:.0f}s before retrying", flush=True)
                time.sleep(wait)
        raise RuntimeError(f"embedding request failed after retries: {last_err}")

    def embed_queries(self, texts: Sequence[str]) -> list[list[float]]:
        return self._create(list(texts))  # one API call for all queries

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        # Proactive pacing for per-minute quotas that count each input text as
        # one request (Gemini free tier: 100/min). 0 disables pacing.
        rpm = self.cfg.embedding_rpm
        out: list[list[float]] = []
        for i in range(0, len(texts), self.batch):
            chunk = list(texts[i : i + self.batch])
            started = time.monotonic()
            out.extend(self._create(chunk))
            if rpm > 0 and i + self.batch < len(texts):
                min_interval = 60.0 * len(chunk) / rpm
                time.sleep(max(0.0, min_interval - (time.monotonic() - started)))
        return out


def _retry_after_seconds(exc: Exception) -> float | None:
    """Seconds to wait from a 429 response, or None if it is not a rate limit."""
    if getattr(exc, "status_code", None) != 429:
        return None
    resp = getattr(exc, "response", None)
    header = resp.headers.get("retry-after") if resp is not None else None
    if header:
        try:
            return float(header) + 1.0
        except ValueError:
            pass
    # Gemini phrases it "retry in 55.8s" or, for daily quotas, "retry in 19h36.1s".
    m = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?([\d.]+)s", str(exc))
    if not m:
        return 30.0
    h, mins, s = m.groups()
    return int(h or 0) * 3600 + int(mins or 0) * 60 + float(s) + 1.0


def get_embedder(cfg: Settings | None = None) -> Embedder:
    cfg = cfg or default_settings
    provider = cfg.embeddings_provider.lower()
    if provider == "hashing":
        return HashingEmbedder(cfg.embedding_dim)
    if provider in {"openai", "dial"}:
        return OpenAICompatibleEmbedder(cfg)
    raise ValueError(f"unknown EMBEDDINGS_PROVIDER: {cfg.embeddings_provider}")
