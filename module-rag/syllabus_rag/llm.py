"""LLM client. EPAM DIAL, OpenAI, or an offline extractive fallback."""
from __future__ import annotations

import threading
import time
from typing import Sequence

from .config import Settings, settings as default_settings
from .embeddings import MAX_QUOTA_WAIT_S, _retry_after_seconds

Message = dict[str, str]


class LLMClient:
    name: str = "base"

    def chat(self, messages: Sequence[Message]) -> str:
        raise NotImplementedError

    @property
    def last_usage(self) -> dict:
        """Token usage of this thread's most recent chat() call (zeros if none)."""
        tls = getattr(self, "_tls", None)
        return dict(getattr(tls, "usage", None) or {"prompt_tokens": 0, "completion_tokens": 0})


class OpenAICompatibleLLM(LLMClient):
    """DIAL exposes an OpenAI-compatible surface at
    {base}/openai/deployments/{deployment}/chat/completions, so the official
    OpenAI SDK drives both providers - only base_url and auth header differ."""

    def __init__(self, cfg: Settings):
        from openai import OpenAI

        self.cfg = cfg
        self.model = cfg.llm_model
        self._tls = threading.local()

        if cfg.llm_provider == "dial":
            if not cfg.dial_api_key:
                raise RuntimeError("LLM_PROVIDER=dial but DIAL_API_KEY is empty")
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
                raise RuntimeError("LLM_PROVIDER=openai but OPENAI_API_KEY is empty")
            # Bounded timeout: the SDK default is 600s, so a stalled hosted
            # model (e.g. Gemini free tier under load) froze the CLI and UI.
            self.client = OpenAI(
                api_key=cfg.openai_api_key,
                # Never None: the SDK would then read OPENAI_BASE_URL itself, and an empty
                # value in .env becomes base_url "" ("missing protocol" error).
                base_url=cfg.openai_base_url or "https://api.openai.com/v1",
                max_retries=1,
                timeout=cfg.llm_timeout,
            )
            self.name = f"openai:{self.model}"

    def chat(self, messages: Sequence[Message]) -> str:
        last_err: Exception | None = None
        kwargs: dict = {}
        # Optional sampling seed (LLM_SEED). Unset in production; the
        # evaluation harness sets it so repeated runs are as stable as the
        # provider allows.
        if self.cfg.llm_seed is not None:
            kwargs["seed"] = self.cfg.llm_seed
        for attempt in range(3):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=list(messages),
                    temperature=self.cfg.llm_temperature,
                    max_tokens=self.cfg.llm_max_tokens,
                    **kwargs,
                )
                # Token usage of the most recent call, per thread, so the
                # evaluator can report tokens/cost per query (also under load).
                u = getattr(resp, "usage", None)
                self._tls.usage = {
                    "prompt_tokens": getattr(u, "prompt_tokens", 0) or 0,
                    "completion_tokens": getattr(u, "completion_tokens", 0) or 0,
                }
                return (resp.choices[0].message.content or "").strip()
            except Exception as exc:
                last_err = exc
                wait = _retry_after_seconds(exc)  # per-minute quota: honour hint
                if wait is not None and wait > MAX_QUOTA_WAIT_S:
                    raise RuntimeError(
                        f"LLM quota exhausted; the provider says retry in "
                        f"{wait / 3600:.1f} h. Details: {exc}"
                    ) from exc
                time.sleep(1.5 * (2**attempt) if wait is None else wait)
        raise RuntimeError(f"LLM request failed after retries: {last_err}")


class OfflineLLM(LLMClient):
    """No-credentials fallback: returns the retrieved passages, labelled.

    It performs no generation, so it cannot hallucinate - and it cannot
    synthesise across sources either. It keeps the UI and the retrieval
    evaluation fully demoable without an API key.
    """

    name = "offline-extractive"

    def chat(self, messages: Sequence[Message]) -> str:
        user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        blocks: list[str] = []
        for line in user.splitlines():
            if line.startswith("[S") and "]" in line:
                blocks.append(line)
        if "No sources" in user or not blocks:
            return (
                "I could not find anything in the indexed course documents that answers "
                "this. (Offline extractive mode: no language model is configured.)"
            )
        return (
            "**Offline extractive mode** - no language model configured, so here are the "
            "retrieved passages verbatim instead of a synthesised answer:\n\n"
            + "\n".join(f"- {b}" for b in blocks[:6])
        )


def get_llm(cfg: Settings | None = None) -> LLMClient:
    cfg = cfg or default_settings
    provider = cfg.llm_provider.lower()
    if provider == "offline":
        return OfflineLLM()
    if provider in {"openai", "dial"}:
        return OpenAICompatibleLLM(cfg)
    raise ValueError(f"unknown LLM_PROVIDER: {cfg.llm_provider}")
