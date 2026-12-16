"""LLM-as-judge: answer correctness, faithfulness and relevance.

Model: JUDGE_MODEL (default gpt-4.1-2025-04-14, a pinned snapshot that is
stronger than the gpt-4o-mini generator and still accepts temperature=0).
Deterministic settings: temperature 0, fixed seed, JSON output mode, and a
disk cache keyed by (model, prompt version, inputs), so an identical answer is
always given an identical grade. The prompts below are reproduced verbatim in
REPORT.md section 4.3.
"""
from __future__ import annotations

import json
import time

from openai import OpenAI

from syllabus_rag.config import Settings

from .cache import DiskCache, key

PROMPT_VERSION = "v1"

CORRECTNESS_SYSTEM = """You grade answers produced by a study assistant that answers questions about a student's four university course syllabuses (CSCI 408, PHYS 421, PLS 120, KAZ 378). You are given the QUESTION, its CATEGORY, a REFERENCE ANSWER written by an expert from the syllabuses, and the assistant's ANSWER.

Grade the ANSWER against the REFERENCE ANSWER on factual correctness and completeness:
- "correct" (score 1): every fact the reference marks as essential is present and right (numbers, dates, percentages, names, rooms), and nothing materially false is asserted. Wording, extra correct detail and citation markers like [S1] do not matter. Facts given in another language (e.g. Kazakh) count if they are correct.
- "partial" (score 0.5): the core answer is right but an essential element is missing (e.g. one of several courses, the grace period, the conflict), or a minor detail is wrong.
- "incorrect" (score 0): the core fact is wrong or missing, the answer is about the wrong course, or it refuses although the reference contains an answer.

Category rules:
- unanswerable: the information is NOT in the syllabuses. "correct" only if the answer clearly says the documents do not contain it (it may mention related facts that ARE in the documents, as the reference does). If it asserts a specific answer that is not in the reference, it is "incorrect" (a hallucination).
- ambiguous: the question does not name a course. "correct" if the answer resolves the ambiguity by answering per course (matching the reference) or by explicitly asking which course while giving the relevant per-course facts. "partial" if it covers only some relevant courses without flagging the ambiguity. "incorrect" if it presents one course's fact as the general answer for all courses, or gives wrong facts.
- If the reference says the sources conflict or a date is unconfirmed, the answer must flag that for "correct"; asserting one value without the caveat is "partial".

Also report "abstained": true if the ANSWER's main message is that the documents do not contain the requested information (a refusal), otherwise false.

Return JSON only: {"verdict": "correct|partial|incorrect", "abstained": true|false, "reason": "<one sentence>"}"""

FAITHFULNESS_SYSTEM = """You check whether an assistant's ANSWER is grounded in the CONTEXT passages it was given (excerpts of university course syllabuses, some in Kazakh). You do NOT judge whether the answer is complete or correct with respect to the world - only whether its claims are supported by the CONTEXT.

1. Split the ANSWER into atomic factual claims about the courses (dates, weights, rules, names, rooms, counts, policies). Ignore citation markers, greetings, offers to help, and statements that information is missing from the documents.
2. For each claim decide "supported": true if the CONTEXT states it or it follows directly from the CONTEXT (including from a Kazakh passage or simple arithmetic over stated numbers); false otherwise.
3. Rate "relevance" 1-5: how directly the ANSWER addresses the QUESTION (5 = directly and fully on point, 1 = off-topic). A clear statement that the documents do not contain the answer is relevance 5 when that is the honest response.

Return JSON only: {"claims": [{"claim": "<text>", "supported": true|false}], "relevance": 1-5}"""

SCORES = {"correct": 1.0, "partial": 0.5, "incorrect": 0.0}


class Judge:
    def __init__(self, cfg: Settings, model: str, seed: int = 42):
        self.model = model
        self.seed = seed
        self.client = OpenAI(
            api_key=cfg.openai_api_key,
            base_url=cfg.openai_base_url or "https://api.openai.com/v1",
            timeout=120,
            max_retries=3,
        )
        self.cache = DiskCache(f"judge_{model}")
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0, "calls": 0, "cache_hits": 0}

    def _call(self, system: str, user: str) -> dict:
        k = key(self.model, PROMPT_VERSION, system, user)
        hit = self.cache.get(k)
        if hit is not None:
            self.usage["cache_hits"] += 1
            return hit
        last: Exception | None = None
        for attempt in range(4):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                    temperature=0,
                    seed=self.seed,
                    response_format={"type": "json_object"},
                    max_tokens=1500,
                )
                out = json.loads(resp.choices[0].message.content or "{}")
                u = resp.usage
                self.usage["prompt_tokens"] += u.prompt_tokens
                self.usage["completion_tokens"] += u.completion_tokens
                self.usage["calls"] += 1
                self.cache.put(k, out)
                return out
            except Exception as exc:  # transient errors / malformed JSON
                last = exc
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"judge failed: {last}")

    def correctness(self, q: dict, answer: str) -> dict:
        user = (
            f"QUESTION\n{q['question']}\n\nCATEGORY\n{q['category']}\n\n"
            f"REFERENCE ANSWER\n{q['reference_answer']}\n\nANSWER\n{answer}"
        )
        out = self._call(CORRECTNESS_SYSTEM, user)
        verdict = str(out.get("verdict", "incorrect")).lower()
        return {
            "verdict": verdict,
            "score": SCORES.get(verdict, 0.0),
            "abstained": bool(out.get("abstained", False)),
            "reason": out.get("reason", ""),
        }

    def faithfulness(self, question: str, context: str, answer: str) -> dict:
        user = f"QUESTION\n{question}\n\nCONTEXT\n{context}\n\nANSWER\n{answer}"
        out = self._call(FAITHFULNESS_SYSTEM, user)
        claims = out.get("claims") or []
        supported = sum(1 for c in claims if c.get("supported"))
        return {
            "n_claims": len(claims),
            "faithfulness": supported / len(claims) if claims else None,
            "unsupported": [c.get("claim", "") for c in claims if not c.get("supported")],
            "relevance": out.get("relevance"),
        }
