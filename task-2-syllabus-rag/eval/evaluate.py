"""Retrieval evaluation against data/eval/questions.jsonl.

Reported metrics
  hit@k        at least one gold document retrieved (questions with gold_any)
  recall@k     fraction of required documents retrieved (questions with gold_all)
  strict@k     all required documents retrieved
  MRR          reciprocal rank of the first gold chunk
  section@k    the expected section was retrieved, where one is declared
  oos_margin   for out-of-scope questions, the top similarity score - lower is
               better, and this is what MIN_SCORE should be tuned against

KAZ378_en is an alias of KAZ378: a Kazakh passage and its English translation
count as the same gold document, since either is a correct retrieval.

With --with-answers the evaluator also calls the LLM and checks the
answer_contains / answer_must_not_contain assertions, which is how the
injection case (q29) and the refusal cases are scored.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from syllabus_rag.config import Settings, settings as default_settings  # noqa: E402
from syllabus_rag.embeddings import get_embedder  # noqa: E402
from syllabus_rag.retrieval import Retriever  # noqa: E402
from syllabus_rag.vectordb import QdrantStore  # noqa: E402

DOC_ALIASES = {"KAZ378_en": "KAZ378"}


def canon(doc_id: str) -> str:
    return DOC_ALIASES.get(doc_id, doc_id)


def load_questions(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def evaluate_mode(
    retriever: Retriever,
    questions: list[dict],
    top_k: int,
    hybrid: bool,
    pipeline=None,
) -> dict:
    hits, rr, strict, recalls, section_hits = [], [], [], [], []
    oos_margins: list[float] = []
    in_scope_scores: list[float] = []
    oos_scores: list[float] = []
    answer_pass: list[bool] = []
    per_question: list[dict] = []
    latencies: list[float] = []

    for q in questions:
        t0 = time.perf_counter()
        res = retriever.retrieve(q["question"], top_k=top_k, hybrid=hybrid)
        latencies.append((time.perf_counter() - t0) * 1000)
        retrieved = [canon(c.payload.get("doc_id", "")) for c in res.chunks]
        if q["type"] == "out_of_scope":
            oos_scores.append(res.dense_top_score)
        else:
            in_scope_scores.append(res.dense_top_score)
        sections = [c.payload.get("section_heading", "") for c in res.chunks]

        gold_any = [canon(d) for d in q.get("gold_any", [])]
        gold_all = [canon(d) for d in q.get("gold_all", [])]
        row: dict = {"id": q["id"], "type": q["type"], "retrieved": retrieved}

        if q["type"] == "out_of_scope":
            top = max((c.score for c in res.chunks), default=0.0)
            oos_margins.append(top)
            row["top_score"] = round(top, 4)
        elif gold_all:
            found = [d for d in gold_all if d in retrieved]
            recalls.append(len(found) / len(gold_all))
            strict.append(len(found) == len(gold_all))
            hits.append(bool(found))
            row["recall"] = round(len(found) / len(gold_all), 3)
            row["missing"] = [d for d in gold_all if d not in retrieved]
        elif gold_any:
            hit = any(d in gold_any for d in retrieved)
            hits.append(hit)
            row["hit"] = hit

        if gold_any or gold_all:
            gold = set(gold_all or gold_any)
            rank = next((i + 1 for i, d in enumerate(retrieved) if d in gold), None)
            rr.append(1.0 / rank if rank else 0.0)
            row["first_gold_rank"] = rank

        if q.get("gold_sections"):
            section_hits.append(any(s in q["gold_sections"] for s in sections))

        if pipeline is not None:
            ans = pipeline.answer(q["question"], top_k=top_k, hybrid=hybrid)
            text = ans.answer
            low = text.lower()
            ok = True
            for needle in q.get("answer_contains", []):
                if str(needle).lower() not in low:
                    ok = False
                    row.setdefault("missing_strings", []).append(needle)
            for bad in q.get("answer_must_not_contain", []):
                if str(bad).lower() in low:
                    ok = False
                    row.setdefault("forbidden_strings", []).append(bad)
            if q["type"] == "out_of_scope":
                refused = any(
                    p in low
                    for p in ("not", "no ", "cannot", "could not", "does not", "nothing")
                )
                ok = ok and refused
                row["refused"] = refused
            answer_pass.append(ok)
            row["answer_ok"] = ok
            row["answer"] = text[:300]

        per_question.append(row)

    def pct(xs) -> float | None:
        return round(100 * sum(xs) / len(xs), 1) if xs else None

    return {
        "top_k": top_k,
        "mode": "hybrid" if hybrid else "dense-only",
        "questions": len(questions),
        f"hit@{top_k}": pct(hits),
        f"recall@{top_k}": pct(recalls),
        f"strict@{top_k}": pct(strict),
        "mrr": round(statistics.mean(rr), 3) if rr else None,
        f"section@{top_k}": pct(section_hits),
        "dense_in_scope_min": round(min(in_scope_scores), 4) if in_scope_scores else None,
        "dense_in_scope_mean": round(statistics.mean(in_scope_scores), 4) if in_scope_scores else None,
        "dense_oos_max": round(max(oos_scores), 4) if oos_scores else None,
        "dense_oos_mean": round(statistics.mean(oos_scores), 4) if oos_scores else None,
        "separation": round(min(in_scope_scores) - max(oos_scores), 4)
        if in_scope_scores and oos_scores else None,
        "answer_pass_rate": pct(answer_pass),
        "latency_ms_median": round(statistics.median(latencies), 1) if latencies else None,
        "per_question": per_question,
    }


def run_eval(
    cfg: Settings | None = None,
    top_k: int = 6,
    hybrid_modes: list[str] | None = None,
    with_answers: bool = False,
) -> dict:
    cfg = cfg or default_settings
    questions = load_questions(cfg.eval_dir / "questions.jsonl")
    store = QdrantStore(cfg)
    if store.count() == 0:
        raise SystemExit("collection is empty - run `python -m syllabus_rag.cli ingest` first")
    embedder = get_embedder(cfg)
    retriever = Retriever(store, embedder, cfg)

    pipeline = None
    if with_answers:
        from syllabus_rag.rag import RagPipeline

        pipeline = RagPipeline(cfg, store=store, embedder=embedder)

    results = {}
    for mode in hybrid_modes or ["hybrid", "dense"]:
        res = evaluate_mode(retriever, questions, top_k, hybrid=(mode == "hybrid"), pipeline=pipeline)
        results[mode] = res

    # ---- report -----------------------------------------------------------
    print(f"\nembedder : {embedder.name} (dim {embedder.dim})")
    print(f"store    : {store.location} / {store.collection} ({store.count()} points)")
    print(f"questions: {len(questions)}   top_k: {top_k}\n")
    keys = [
        f"hit@{top_k}", f"recall@{top_k}", f"strict@{top_k}", "mrr",
        f"section@{top_k}", "dense_in_scope_min", "dense_in_scope_mean", "dense_oos_max",
        "dense_oos_mean", "separation", "answer_pass_rate", "latency_ms_median",
    ]
    width = max(len(k) for k in keys) + 2
    header = "metric".ljust(width) + "".join(m.rjust(14) for m in results)
    print(header)
    print("-" * len(header))
    for k in keys:
        row = k.ljust(width)
        for m in results:
            v = results[m].get(k)
            row += ("-" if v is None else str(v)).rjust(14)
        print(row)

    print("\nby question type (hit rate, hybrid):")
    primary = results.get("hybrid") or next(iter(results.values()))
    by_type: dict[str, list[bool]] = {}
    for row in primary["per_question"]:
        if "hit" in row:
            by_type.setdefault(row["type"], []).append(row["hit"])
        elif "recall" in row:
            by_type.setdefault(row["type"], []).append(row["recall"] == 1.0)
    for t, xs in sorted(by_type.items()):
        print(f"  {t:<14} {sum(xs)}/{len(xs)}")

    misses = [r for r in primary["per_question"] if r.get("hit") is False or r.get("missing")]
    if misses:
        print("\nmisses:")
        for r in misses:
            detail = r.get("missing") or r["retrieved"][:3]
            print(f"  {r['id']} ({r['type']}): {detail}")

    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = out_dir / f"eval-{embedder.name.replace(':', '_')}-{stamp}.json"
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nsaved: {out.relative_to(Path(__file__).resolve().parent.parent)}")
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-k", type=int, default=6)
    ap.add_argument("--modes", default="hybrid,dense")
    ap.add_argument("--with-answers", action="store_true")
    a = ap.parse_args()
    run_eval(top_k=a.top_k, hybrid_modes=a.modes.split(","), with_answers=a.with_answers)
