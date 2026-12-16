"""Tiny append-only JSONL disk cache, keyed by a SHA-256 of (namespace, inputs).

Used for (a) embedding vectors, so reruns retrieve from bit-identical vectors
(OpenAI embeddings jitter in the last decimals), and (b) LLM-judge verdicts, so
an identical answer always receives the identical grade. Generation is never
cached - it is re-measured on every run.
"""
from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path
from typing import Any

CACHE_DIR = Path(__file__).resolve().parent / "cache"


def key(*parts: Any) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


class DiskCache:
    def __init__(self, name: str):
        CACHE_DIR.mkdir(exist_ok=True)
        self.path = CACHE_DIR / f"{name}.jsonl"
        self._lock = threading.Lock()
        self._data: dict[str, Any] = {}
        if self.path.exists():
            with self.path.open(encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        rec = json.loads(line)
                        self._data[rec["k"]] = rec["v"]

    def get(self, k: str) -> Any | None:
        return self._data.get(k)

    def put(self, k: str, v: Any) -> None:
        with self._lock:
            if k in self._data:
                return
            self._data[k] = v
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"k": k, "v": v}, ensure_ascii=False) + "\n")
