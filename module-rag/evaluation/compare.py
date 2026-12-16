"""Side-by-side comparison of two runs (every metric x condition, abs and rel change).

    python evaluation/compare.py baseline enhanced_rerank           # latest run of each config
    python evaluation/compare.py results/baseline/2026... results/x/2026...  --out evaluation/results/cmp.md
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evaluation  # noqa: E402,F401
from evaluation.report import GENERATION, LOWER_IS_BETTER, PRIMARY, RETRIEVAL, fmt, table  # noqa: E402

EVAL_DIR = Path(__file__).resolve().parent


def resolve(ref: str) -> Path:
    p = Path(ref)
    if p.is_dir() and (p / "metrics.json").exists():
        return p
    p = EVAL_DIR / ref
    if p.is_dir() and (p / "metrics.json").exists():
        return p
    cfg_dir = EVAL_DIR / "results" / ref
    latest = (cfg_dir / "latest.txt").read_text(encoding="utf-8").strip()
    return cfg_dir / latest


def delta(metric: str, a, b) -> tuple[str, str, str]:
    if a is None or b is None or isinstance(a, bool):
        return "n/a", "n/a", ""
    d = b - a
    rel = f"{100 * d / a:+.1f}%" if a else ("n/a" if d else "0.0%")
    better = (d < 0) if metric in LOWER_IS_BETTER else (d > 0)
    mark = "" if abs(d) < 1e-12 else ("better" if better else "worse")
    s = fmt(metric, abs(d))
    return ("-" if d < 0 else "+") + s, rel, mark


def compare(a_dir: Path, b_dir: Path, a_name: str, b_name: str) -> str:
    A = json.loads((a_dir / "metrics.json").read_text(encoding="utf-8"))
    B = json.loads((b_dir / "metrics.json").read_text(encoding="utf-8"))
    out = [f"## Comparison: `{a_name}` ({a_dir.name}) vs `{b_name}` ({b_dir.name})", ""]
    spec = PRIMARY + RETRIEVAL + GENERATION + [("oos_separation", "OOS separation")]
    for cond in A["conditions"]:
        if cond not in B["conditions"]:
            continue
        ma, mb = A["conditions"][cond], B["conditions"][cond]
        rows = []
        for key, label in spec:
            va, vb = ma.get(key), mb.get(key)
            if va is None and vb is None:
                continue
            d, rel, mark = delta(key, va, vb)
            rows.append([label, fmt(key, va), fmt(key, vb), d, rel, mark])
        out += [f"### condition `{cond}`", "", table(["metric", a_name, b_name, "abs change", "rel change", ""], rows), ""]
    if "main" in A["conditions"] and "main" in B["conditions"]:
        ca, cb = A["conditions"]["main"]["by_category"], B["conditions"]["main"]["by_category"]
        rows = []
        for cat in ca:
            for key in ("evidence_recall", "answer_correctness"):
                va, vb = ca[cat].get(key), cb.get(cat, {}).get(key)
                if va is None and vb is None:
                    continue
                d, rel, mark = delta(key, va, vb)
                rows.append([f"{cat} ({ca[cat]['n']})", key, fmt(key, va), fmt(key, vb), d, rel])
        out += ["### by category (main)", "", table(["category (n)", "metric", a_name, b_name, "abs change", "rel change"], rows), ""]
    la, lb = (A.get("load") or {}).get("runs", {}), (B.get("load") or {}).get("runs", {})
    if la and lb:
        rows = []
        for w in la:
            if w in lb:
                for key in ("latency_ms_p50", "latency_ms_p95", "throughput_qps", "errors"):
                    d, rel, mark = delta(key, la[w][key], lb[w][key])
                    rows.append([w, key, fmt(key, la[w][key]), fmt(key, lb[w][key]), d, rel])
        out += ["### concurrent load", "", table(["load", "metric", a_name, b_name, "abs change", "rel change"], rows), ""]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--out", default="")
    x = ap.parse_args()
    a_dir, b_dir = resolve(x.a), resolve(x.b)
    md = compare(a_dir, b_dir, Path(x.a).name, Path(x.b).name)
    out = Path(x.out) if x.out else EVAL_DIR / "results" / f"compare_{Path(x.a).name}_vs_{Path(x.b).name}.md"
    out.write_text(md, encoding="utf-8")
    print(md)
    print(f"\nsaved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
