"""Reproduce the REPORT.md section 15 table (answer error rates) from stored runs.

    python evaluation/error_rates.py

No API calls: reads per_question.jsonl of the listed runs and recomputes, per
run, from the judge verdicts already stored there:
  error rate          = mean(1 - correctness score)          (lower is better)
  not fully correct   = share of answers graded partial or incorrect
  course not named    = correctness on questions without a course name
                        (category ambiguous or tag course_not_named, n=10)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evaluation  # noqa: E402,F401

RES = Path(__file__).resolve().parent / "results"
RUNS = {
    "baseline": RES / "baseline" / "20261216-154503",
    "iter1": RES / "iter1_strict_prompt" / "20261216-155951",
    "iter1 (repeat)": RES / "iter1_strict_prompt" / "20261216-222543-repeat",
    "iter2": RES / "iter2_query_rewrite" / "20261216-215914",
}


def rates(rows: list[dict]) -> dict:
    g = [r for r in rows if "judge" in r]
    cnn = [r for r in g if r["category"] == "ambiguous" or "course_not_named" in r["tags"]]
    return {
        "n": len(g),
        "error_rate": sum(1 - r["judge"]["score"] for r in g) / len(g),
        "not_fully_correct": sum(r["judge"]["score"] < 1 for r in g) / len(g),
        "correctness_course_not_named": sum(r["judge"]["score"] for r in cnn) / len(cnn),
        "n_course_not_named": len(cnn),
    }


def main() -> None:
    print(f"{'run':16} {'condition':13} {'n':>3} {'error':>7} {'not fully':>10} {'course-not-named':>17}")
    for name, d in RUNS.items():
        rows = [json.loads(l) for l in (d / "per_question.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        for cond in ("main", "query=typos"):
            sub = [r for r in rows if r["condition"] == cond]
            if not any("judge" in r for r in sub):
                continue
            x = rates(sub)
            print(f"{name:16} {cond:13} {x['n']:>3} {x['error_rate']:>7.3f} {x['not_fully_correct']:>10.3f} "
                  f"{x['correctness_course_not_named']:>12.3f} (n={x['n_course_not_named']})")


if __name__ == "__main__":
    main()
