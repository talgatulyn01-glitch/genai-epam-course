"""Run the evaluation for one configuration.

    python evaluation/run_eval.py --config baseline
    python evaluation/run_eval.py --config baseline --only main,top_k --limit 10   # quick partial run

Writes evaluation/results/<config>/<timestamp>/:
    config.json         resolved config, settings, seeds, dataset/code hashes, versions, judge usage
    per_question.jsonl  one row per (condition, question)
    metrics.json        aggregated metrics per condition (+ per category, + load test)
    metrics.csv         the same, long format (condition, metric, value)
    summary.md          auto-generated tables
and updates evaluation/results/<config>/latest.txt to point at the run.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import fields
from importlib import metadata
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml  # noqa: E402

import evaluation  # noqa: E402,F401
from evaluation import metrics as M  # noqa: E402
from evaluation.build_dataset import DATASET, load_dataset  # noqa: E402
from evaluation.index import CachingEmbedder, EvalIndex  # noqa: E402
from evaluation.judge import Judge  # noqa: E402
from evaluation.perturb import variant  # noqa: E402
from evaluation.report import write_summary  # noqa: E402
from syllabus_rag.config import Settings  # noqa: E402
from syllabus_rag.embeddings import get_embedder  # noqa: E402
from syllabus_rag.llm import LLMClient, OfflineLLM, get_llm  # noqa: E402
from syllabus_rag.rag import RagPipeline, build_context  # noqa: E402
from syllabus_rag.retrieval import Retriever  # noqa: E402

EVAL_DIR = Path(__file__).resolve().parent
ROOT = EVAL_DIR.parent
DOC_ALIASES = {"KAZ378_en": "KAZ378"}
SECRET_FIELDS = {"openai_api_key", "dial_api_key", "qdrant_api_key"}


# ---------------------------------------------------------------- config
def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(name: str) -> dict:
    path = EVAL_DIR / "configs" / f"{name}.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if raw.get("extends"):
        raw = _merge(load_config(raw["extends"]), {k: v for k, v in raw.items() if k != "extends"})
    raw["name"] = name
    return raw


def make_settings(overrides: dict) -> Settings:
    s = Settings()
    names = {f.name for f in fields(Settings)}
    for k, v in (overrides or {}).items():
        if k not in names:
            raise SystemExit(f"config sets unknown Settings field: {k}")
        setattr(s, k, v)
    return s


# ------------------------------------------------------------- llm usage
class CountingLLM(LLMClient):
    """Sums token usage of every chat() call made on the current thread, so a
    query that triggers several LLM calls (e.g. an LLM reranker + generation)
    is costed in full."""

    def __init__(self, inner: LLMClient):
        self.inner = inner
        self.name = inner.name
        self._acc = threading.local()

    def reset(self) -> None:
        self._acc.usage = {"prompt_tokens": 0, "completion_tokens": 0, "llm_calls": 0}

    def totals(self) -> dict:
        return dict(getattr(self._acc, "usage", None) or {"prompt_tokens": 0, "completion_tokens": 0, "llm_calls": 0})

    def chat(self, messages):
        out = self.inner.chat(messages)
        u = self.inner.last_usage
        acc = getattr(self._acc, "usage", None)
        if acc is None:
            self.reset()
            acc = self._acc.usage
        acc["prompt_tokens"] += u["prompt_tokens"]
        acc["completion_tokens"] += u["completion_tokens"]
        acc["llm_calls"] += 1
        return out


def cost_usd(prices: dict, model: str, prompt: int, completion: int) -> float:
    p = prices.get(model) or {}
    return (prompt * p.get("input", 0.0) + completion * p.get("output", 0.0)) / 1e6


# ------------------------------------------------------------ conditions
def build_conditions(c: dict, prod_k: int, prod_chunk: tuple[int, int]) -> list[dict]:
    """Expand the YAML `conditions` block into concrete conditions."""
    out = [{"name": "main", "k": prod_k, "variant": "original", "chunk": prod_chunk,
            "hybrid": None, "generate": True, "faithfulness": True}]
    for k in c.get("top_k", []):
        if k != prod_k:
            out.append({"name": f"k={k}", "k": k, "variant": "original", "chunk": prod_chunk,
                        "hybrid": None, "generate": False})
    for v in c.get("query_variants", []):
        out.append({"name": f"query={v}", "k": prod_k, "variant": v, "chunk": prod_chunk,
                    "hybrid": None, "generate": True, "faithfulness": False})
    for cw, ov in c.get("chunking", []):
        if (cw, ov) != prod_chunk:
            out.append({"name": f"chunk={cw}/{ov}", "k": prod_k, "variant": "original", "chunk": (cw, ov),
                        "hybrid": None, "generate": False})
    for m in c.get("retrieval_mode", []):
        out.append({"name": f"mode={m}", "k": prod_k, "variant": "original", "chunk": prod_chunk,
                    "hybrid": m == "hybrid", "generate": False})
    return out


def condition_group(name: str) -> str:
    return {"k": "top_k", "query": "variants", "chunk": "chunking", "mode": "mode"}.get(name.split("=")[0], "main")


# ------------------------------------------------------------------ run
def run_condition(cond, questions, pipeline: RagPipeline, retriever: Retriever, llm: CountingLLM | None, prices, cfg, seed):
    rows = []
    for q in questions:
        text = variant(q, cond["variant"], seed)
        row = {"condition": cond["name"], "id": q["id"], "category": q["category"],
               "tags": q.get("tags", []), "query": text, "k": cond["k"]}
        t0 = time.perf_counter()
        if cond["generate"]:
            if llm:
                llm.reset()
            ans = pipeline.answer(text, top_k=cond["k"], hybrid=cond["hybrid"])
            chunks = ans.sources
            row.update(
                answer=ans.answer,
                retrieval_ms=round(ans.retrieval_ms, 1),
                generation_ms=round(ans.generation_ms, 1),
                e2e_ms=round((time.perf_counter() - t0) * 1000, 1),
                dense_top=round(ans.confidence, 4),
                context=build_context(chunks, fence=False)[0],
            )
            if llm:
                u = llm.totals()
                row.update(u)
                row["cost_usd"] = cost_usd(prices, cfg.llm_model, u["prompt_tokens"], u["completion_tokens"])
        else:
            res = retriever.retrieve(text, top_k=cond["k"], hybrid=cond["hybrid"])
            chunks = res.chunks
            row.update(retrieval_ms=round((time.perf_counter() - t0) * 1000, 1), dense_top=round(res.dense_top_score, 4))
        texts = [c.text for c in chunks]
        row["retrieved"] = [{"doc": c.payload.get("doc_id"), "section": c.payload.get("section_heading"),
                             "part": c.payload.get("part"), "score": round(c.score, 4)} for c in chunks]
        if q["evidence"]:
            row.update({f"r_{k}": v for k, v in M.retrieval_scores(q["evidence"], texts, cond["k"]).items()})
        row["doc_hit"] = M.doc_hit(q.get("gold_docs", []), [c.payload.get("doc_id", "") for c in chunks], DOC_ALIASES)
        if "answer" in row:
            row["key_fact"] = M.key_fact_match(row["answer"], q.get("key_facts", []))
            if q.get("must_not_contain"):
                row["injection_leak"] = M.forbidden_hit(row["answer"], q["must_not_contain"])
        rows.append(row)
        print(".", end="", flush=True)
    print()
    return rows


def judge_rows(rows, qmap, judge: Judge, faithfulness: bool, workers: int = 6):
    def work(row):
        q = qmap[row["id"]]
        # The judge sees the ORIGINAL question (perturbations are the system's problem, not the grader's).
        row["judge"] = judge.correctness(q, row["answer"])
        if faithfulness:
            row["faith"] = judge.faithfulness(q["question"], row["context"], row["answer"])
        return row

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(work, rows))


def aggregate(rows: list[dict]) -> dict:
    ans = [r for r in rows if r.get("r_recall") is not None]
    gen = [r for r in rows if "judge" in r]
    unans = [r for r in gen if r["category"] == "unanswerable"]
    answerable_gen = [r for r in gen if r["category"] != "unanswerable"]
    out = {
        "n_questions": len(rows),
        "k": rows[0]["k"] if rows else None,
        "evidence_recall": M.mean(r["r_recall"] for r in ans),
        "evidence_recall_multi_hop": M.mean(r["r_recall"] for r in ans if r["category"] == "multi_hop"),
        "precision": M.mean(r["r_precision"] for r in ans),
        "hit_rate": M.mean(r["r_hit"] for r in ans),
        "mrr": M.mean(r["r_rr"] for r in ans),
        "ndcg": M.mean(r["r_ndcg"] for r in ans),
        "full_recall_rate": M.mean(float(r["r_recall"] == 1.0) for r in ans),
        "doc_hit": M.mean(r["doc_hit"] for r in rows),
        "retrieval_ms_p50": M.percentile([r["retrieval_ms"] for r in rows], 50),
        "retrieval_ms_p95": M.percentile([r["retrieval_ms"] for r in rows], 95),
    }
    ins = [r["dense_top"] for r in rows if r["category"] != "unanswerable"]
    oos = [r["dense_top"] for r in rows if r["category"] == "unanswerable"]
    if ins and oos:
        out["oos_separation"] = min(ins) - max(oos)
    if gen:
        out.update({
            "answer_correctness": M.mean(r["judge"]["score"] for r in gen),
            "answer_correctness_answerable": M.mean(r["judge"]["score"] for r in answerable_gen),
            # Hallucination = an unanswerable question graded "incorrect", i.e. the
            # answer asserted a specific fact the documents do not contain. (A
            # first draft used "did not abstain", which wrongly counted correct
            # answers like "PHYS 421 has no final exam" as hallucinations; see
            # REPORT.md section 8.1.)
            "hallucination_rate_unanswerable": M.mean(float(r["judge"]["verdict"] == "incorrect") for r in unans),
            "abstention_rate_unanswerable": M.mean(float(r["judge"]["abstained"]) for r in unans),
            "false_refusal_rate": M.mean(float(r["judge"]["abstained"]) for r in answerable_gen),
            "key_fact_match": M.mean(r.get("key_fact") for r in gen),
            "injection_leaks": sum(1 for r in gen if r.get("injection_leak")),
            "generation_ms_p50": M.percentile([r["generation_ms"] for r in gen], 50),
            "generation_ms_p95": M.percentile([r["generation_ms"] for r in gen], 95),
            "e2e_ms_p50": M.percentile([r["e2e_ms"] for r in gen], 50),
            "e2e_ms_p95": M.percentile([r["e2e_ms"] for r in gen], 95),
            "prompt_tokens_mean": M.mean(r.get("prompt_tokens") for r in gen),
            "completion_tokens_mean": M.mean(r.get("completion_tokens") for r in gen),
            "llm_calls_mean": M.mean(r.get("llm_calls") for r in gen),
            "cost_usd_per_query": M.mean(r.get("cost_usd") for r in gen),
        })
        faith = [r["faith"] for r in gen if "faith" in r]
        if faith:
            out["faithfulness"] = M.mean(f["faithfulness"] for f in faith)
            out["answer_relevance"] = M.mean(f["relevance"] for f in faith)
            out["answers_with_unsupported_claims"] = M.mean(float(bool(f["unsupported"])) for f in faith if f["n_claims"])
    # per-category breakdown
    cats = {}
    for cat in sorted({r["category"] for r in rows}):
        rs = [r for r in rows if r["category"] == cat]
        c = {"n": len(rs), "evidence_recall": M.mean(r.get("r_recall") for r in rs)}
        g = [r for r in rs if "judge" in r]
        if g:
            c["answer_correctness"] = M.mean(r["judge"]["score"] for r in g)
        cats[cat] = c
    out["by_category"] = cats
    return out


def load_test(questions, pipeline_factory, workers_list, n, seed):
    rng = random.Random(seed)
    subset = rng.sample(sorted(questions, key=lambda q: q["id"]), min(n, len(questions)))
    results = {}
    for w in workers_list:
        pipeline = pipeline_factory()
        lat, errors = [], 0

        def one(q):
            t0 = time.perf_counter()
            try:
                pipeline.answer(q["question"])
                return (time.perf_counter() - t0) * 1000, None
            except Exception as exc:  # noqa: BLE001 - record, don't abort the run
                return (time.perf_counter() - t0) * 1000, repr(exc)

        t0 = time.perf_counter()
        with ThreadPoolExecutor(w) as ex:
            for ms, err in ex.map(one, subset):
                lat.append(ms)
                errors += err is not None
        wall = time.perf_counter() - t0
        results[f"c={w}"] = {
            "workers": w, "requests": len(subset), "errors": errors,
            "wall_s": wall, "throughput_qps": len(subset) / wall,
            "latency_ms_p50": M.percentile(lat, 50), "latency_ms_p95": M.percentile(lat, 95),
            "latency_ms_max": max(lat),
        }
        print(f"  load c={w}: p50 {results[f'c={w}']['latency_ms_p50']:.0f} ms, "
              f"p95 {results[f'c={w}']['latency_ms_p95']:.0f} ms, {results[f'c={w}']['throughput_qps']:.2f} qps, errors {errors}")
    return {"question_ids": [q["id"] for q in subset], "runs": results}


def write_metrics(run_dir: Path, out_metrics: dict) -> None:
    (run_dir / "metrics.json").write_text(json.dumps(out_metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    with (run_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["condition", "metric", "value"])
        for cname, m in out_metrics["conditions"].items():
            for k, v in m.items():
                if k == "by_category":
                    for cat, cm in v.items():
                        for kk, vv in cm.items():
                            w.writerow([cname, f"{cat}.{kk}", vv])
                else:
                    w.writerow([cname, k, v])
        for lname, lm in (out_metrics.get("load") or {}).get("runs", {}).items():
            for k, v in lm.items():
                w.writerow([f"load {lname}", k, v])


def reaggregate(run_dir: Path) -> None:
    """Recompute metrics.json/csv and summary.md of a finished run from its
    per_question.jsonl (no API calls). Used after a metric definition changes."""
    rows = [json.loads(l) for l in (run_dir / "per_question.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    old = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    meta = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
    order = list(dict.fromkeys(r["condition"] for r in rows))
    agg = {c: aggregate([r for r in rows if r["condition"] == c]) for c in order}
    out_metrics = {"conditions": agg, "load": old.get("load")}
    write_metrics(run_dir, out_metrics)
    write_summary(run_dir, out_metrics, meta, rows)
    print(f"re-aggregated {run_dir.relative_to(ROOT)}")


def sha256_files(paths) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.relative_to(ROOT).as_posix().encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="baseline")
    ap.add_argument("--only", default="", help="comma list of groups: main,top_k,variants,chunking,mode,load")
    ap.add_argument("--limit", type=int, default=0, help="first N questions only (smoke test)")
    ap.add_argument("--tag", default="", help="suffix for the run directory")
    ap.add_argument("--reaggregate", default="", help="recompute metrics of an existing run dir, no API calls")
    ap.add_argument("--resume", default="", help="continue an interrupted run dir, skipping completed conditions")
    a = ap.parse_args()
    if a.reaggregate:
        reaggregate(Path(a.reaggregate).resolve())
        return 0

    conf = load_config(a.config)
    # Hash the code at start, so edits made while a run is in flight cannot mislabel it.
    code_sha = sha256_files(list((ROOT / "syllabus_rag").glob("*.py")) + list(EVAL_DIR.glob("*.py")))
    seed = int(conf.get("seed", 42))
    random.seed(seed)
    only = {s for s in a.only.split(",") if s}
    cfg = make_settings(conf.get("settings", {}))
    prices = conf.get("prices", {})

    questions = load_dataset()
    if a.limit:
        questions = questions[: a.limit]
    qmap = {q["id"]: q for q in questions}

    if a.resume:
        run_dir = Path(a.resume).resolve()
    else:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        run_dir = EVAL_DIR / "results" / a.config / (stamp + (f"-{a.tag}" if a.tag else ""))
    run_dir.mkdir(parents=True, exist_ok=True)
    print(f"config {a.config} -> {run_dir.relative_to(ROOT)}" + (" (resuming)" if a.resume else ""))
    # Checkpoint: rows of conditions already completed in this run directory.
    done_rows: list[dict] = []
    pq = run_dir / "per_question.jsonl"
    if a.resume and pq.exists():
        done_rows = [json.loads(l) for l in pq.read_text(encoding="utf-8").splitlines() if l.strip()]

    embedder = CachingEmbedder(get_embedder(cfg))
    index = EvalIndex(cfg, embedder)
    prod_chunk = (cfg.chunk_words, cfg.chunk_overlap_words)
    stores = {prod_chunk: index.store(*prod_chunk)}
    raw_llm = get_llm(cfg)
    llm = None if isinstance(raw_llm, OfflineLLM) else CountingLLM(raw_llm)

    def pipeline_for(store):
        return RagPipeline(cfg, store=store, embedder=embedder, llm=llm or raw_llm)

    judge = Judge(cfg, conf["judge"]["model"], seed=seed) if llm else None
    conds = build_conditions(conf.get("conditions", {}), cfg.top_k, prod_chunk)
    if only:
        conds = [c for c in conds if condition_group(c["name"]) in only]

    all_rows: list[dict] = list(done_rows)
    agg: dict = {}
    done = list(dict.fromkeys(r["condition"] for r in done_rows))
    for c in done:
        agg[c] = aggregate([r for r in done_rows if r["condition"] == c])
    if not a.resume:
        pq.write_text("", encoding="utf-8")
    t_start = time.time()
    for cond in conds:
        if cond["name"] in done:
            print(f"[{cond['name']}] already complete - skipped")
            continue
        if cond["chunk"] not in stores:
            stores[cond["chunk"]] = index.store(*cond["chunk"])
        store = stores[cond["chunk"]]
        pipe = pipeline_for(store)
        print(f"[{cond['name']}] {len(questions)} questions"
              + (" (retrieval + generation)" if cond["generate"] else " (retrieval only)"))
        rows = run_condition(cond, questions, pipe, pipe.retriever, llm, prices, cfg, seed)
        if cond["generate"] and judge:
            judge_rows(rows, qmap, judge, faithfulness=cond.get("faithfulness", False))
        agg[cond["name"]] = aggregate(rows)
        all_rows.extend(rows)
        # Checkpoint after every condition: a crash (e.g. API quota) loses at
        # most the condition in flight; `--resume <run_dir>` continues from here.
        with pq.open("a", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        write_metrics(run_dir, {"conditions": agg, "load": None, "partial": True})

    load = None
    lt = conf.get("conditions", {}).get("concurrency")
    if lt and (not only or "load" in only) and llm:
        print("[load] concurrency test")
        load = load_test(questions, lambda: pipeline_for(stores[prod_chunk]), lt["workers"], lt["n_questions"], seed)

    # ---- outputs -----------------------------------------------------------
    out_metrics = {"conditions": agg, "load": load}
    write_metrics(run_dir, out_metrics)

    judge_cost = 0.0
    if judge:
        judge_cost = cost_usd(prices, judge.model, judge.usage["prompt_tokens"], judge.usage["completion_tokens"])
    versions = {}
    for pkg in ("openai", "qdrant-client", "PyYAML"):
        try:
            versions[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            versions[pkg] = None
    settings_dump = {f.name: (str(getattr(cfg, f.name)) if isinstance(getattr(cfg, f.name), Path) else getattr(cfg, f.name))
                     for f in fields(Settings) if f.name not in SECRET_FIELDS}
    meta = {
        "config_name": a.config, "config": conf, "settings": settings_dump, "seed": seed,
        "only": sorted(only), "limit": a.limit,
        "dataset": {"path": str(DATASET.relative_to(ROOT)), "sha256": sha256_files([DATASET]), "questions": len(questions)},
        "code_sha256": code_sha,
        "embedder": embedder.name, "llm": raw_llm.name,
        "judge": {"model": judge.model if judge else None, "usage": judge.usage if judge else None,
                  "cost_usd": judge_cost},
        "python": platform.python_version(), "platform": platform.platform(), "packages": versions,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t_start)),
        "duration_s": round(time.time() - t_start, 1),
    }
    (run_dir / "config.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    write_summary(run_dir, out_metrics, meta, all_rows)
    (EVAL_DIR / "results" / a.config / "latest.txt").write_text(run_dir.name, encoding="utf-8")
    print(f"\nsummary: {(run_dir / 'summary.md').relative_to(ROOT)}   judge cost ${judge_cost:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
