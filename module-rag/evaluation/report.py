"""Markdown rendering for run summaries and comparisons."""
from __future__ import annotations

from pathlib import Path

PRIMARY = [("evidence_recall", "Evidence Recall@k"), ("evidence_recall_multi_hop", "Recall@k multi-hop"),
           ("answer_correctness", "Answer correctness")]
RETRIEVAL = [("precision", "Precision@k"), ("hit_rate", "Hit@k"), ("mrr", "MRR"), ("ndcg", "nDCG@k"),
             ("full_recall_rate", "All evidence found"), ("doc_hit", "Doc hit@k"),
             ("retrieval_ms_p50", "Retr. p50 ms"), ("retrieval_ms_p95", "Retr. p95 ms")]
GENERATION = [("answer_correctness_answerable", "Correctness (answerable)"),
              ("hallucination_rate_unanswerable", "Hallucination (unanswerable)"),
              ("abstention_rate_unanswerable", "Abstains (unanswerable)"),
              ("false_refusal_rate", "False refusal"), ("faithfulness", "Faithfulness"),
              ("answers_with_unsupported_claims", "Answers w/ unsupported claim"),
              ("answer_relevance", "Relevance (1-5)"), ("key_fact_match", "Key-fact match"),
              ("injection_leaks", "Injection leaks"),
              ("generation_ms_p50", "Gen p50 ms"), ("e2e_ms_p50", "E2E p50 ms"), ("e2e_ms_p95", "E2E p95 ms"),
              ("prompt_tokens_mean", "Prompt tok"), ("completion_tokens_mean", "Compl. tok"),
              ("llm_calls_mean", "LLM calls"), ("cost_usd_per_query", "$/query")]
LOWER_IS_BETTER = {"hallucination_rate_unanswerable", "false_refusal_rate", "answers_with_unsupported_claims",
                   "injection_leaks", "retrieval_ms_p50", "retrieval_ms_p95", "generation_ms_p50",
                   "generation_ms_p95", "e2e_ms_p50", "e2e_ms_p95", "prompt_tokens_mean",
                   "completion_tokens_mean", "cost_usd_per_query", "llm_calls_mean",
                   "latency_ms_p50", "latency_ms_p95", "latency_ms_max", "errors", "wall_s"}


def fmt(metric: str, v) -> str:
    if v is None:
        return "-"
    if isinstance(v, bool):
        return str(v)
    if "usd" in metric:
        return f"{v:.5f}"
    if metric.endswith("_ms") or "_ms_" in metric or "tokens" in metric or metric == "wall_s":
        return f"{v:.0f}"
    if metric in ("injection_leaks", "n_questions", "k", "errors", "requests", "workers", "n"):
        return f"{int(v)}"
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v)


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def metric_table(conds: dict, spec, only_with: str | None = None) -> str:
    names = [n for n, m in conds.items() if only_with is None or m.get(only_with) is not None]
    header = ["condition", "k"] + [label for _, label in spec]
    rows = [[n, fmt("k", conds[n].get("k"))] + [fmt(key, conds[n].get(key)) for key, _ in spec] for n in names]
    return table(header, rows)


def write_summary(run_dir: Path, metrics: dict, meta: dict, rows: list[dict]) -> None:
    conds = metrics["conditions"]
    out = [f"# Evaluation summary - `{meta['config_name']}`", "",
           f"- run: `{run_dir.name}` (started {meta['started']}, {meta['duration_s']} s)",
           f"- embedder `{meta['embedder']}`, generator `{meta['llm']}`, judge `{meta['judge']['model']}`",
           f"- dataset `{meta['dataset']['path']}` ({meta['dataset']['questions']} questions, sha256 {meta['dataset']['sha256']}), "
           f"seed {meta['seed']}, code {meta['code_sha256']}",
           f"- judge usage: {meta['judge']['usage']}, cost ${meta['judge']['cost_usd']:.3f}", "",
           "## Primary metrics", "", metric_table(conds, PRIMARY), "",
           "## Retrieval (secondary)", "", metric_table(conds, RETRIEVAL), "",
           "## Generation and operations (secondary)", "",
           metric_table(conds, GENERATION, only_with="answer_correctness"), ""]
    if "main" in conds:
        cats = conds["main"]["by_category"]
        out += ["## By category (main condition)", "",
                table(["category", "n", "Evidence Recall@k", "Answer correctness"],
                      [[c, fmt("n", m["n"]), fmt("r", m.get("evidence_recall")), fmt("r", m.get("answer_correctness"))]
                       for c, m in cats.items()]), ""]
        if conds["main"].get("oos_separation") is not None:
            out += [f"Out-of-scope separation (min in-scope dense cosine - max unanswerable): "
                    f"{conds['main']['oos_separation']:.4f}", ""]
    load = metrics.get("load")
    if load:
        out += ["## Concurrent load (end-to-end, same 20-question subset)", "",
                table(["workers", "requests", "errors", "p50 ms", "p95 ms", "max ms", "throughput q/s"],
                      [[fmt("workers", r["workers"]), fmt("requests", r["requests"]), fmt("errors", r["errors"]),
                        fmt("latency_ms_p50", r["latency_ms_p50"]), fmt("latency_ms_p95", r["latency_ms_p95"]),
                        fmt("latency_ms_max", r["latency_ms_max"]), f"{r['throughput_qps']:.2f}"]
                       for r in load["runs"].values()]), ""]
    main_rows = [r for r in rows if r["condition"] == "main"]
    if main_rows:
        out += ["## Failures in the main condition", "", "### Retrieval: evidence not in top-k", ""]
        from evaluation.build_dataset import load_dataset
        qmap = {q["id"]: q for q in load_dataset()}
        for r in main_rows:
            if r.get("r_recall") is not None and r["r_recall"] < 1:
                miss = [qmap[r["id"]]["evidence"][i][0][:70] for i in r["r_missing_items"]]
                docs = ", ".join(f"{x['doc']}:{(x['section'] or '')[:25]}" for x in r["retrieved"])
                out.append(f"- **{r['id']}** ({r['category']}) recall {r['r_recall']:.2f} - missing {miss}; retrieved [{docs}]")
        out += ["", "### Generation: answer not fully correct", ""]
        for r in main_rows:
            j = r.get("judge")
            if j and j["score"] < 1:
                ans = " ".join(r["answer"].split())[:260]
                out.append(f"- **{r['id']}** ({r['category']}) {j['verdict']}: {j['reason']}  \n  > {ans}")
        out.append("")
    (run_dir / "summary.md").write_text("\n".join(out), encoding="utf-8")
