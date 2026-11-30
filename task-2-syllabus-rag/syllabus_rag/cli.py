"""Command-line interface (project requirement #7, CLI variant).

  python -m syllabus_rag.cli ingest --recreate
  python -m syllabus_rag.cli ask "How much is the final worth in PLS 120?"
  python -m syllabus_rag.cli search "attendance" --course KAZ378 --top-k 5
  python -m syllabus_rag.cli eval
  python -m syllabus_rag.cli stats
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from syllabus_rag.config import settings  # noqa: E402
from syllabus_rag.vectordb import QdrantStore  # noqa: E402


def cmd_ingest(args) -> None:
    from syllabus_rag.ingest import ingest

    ingest(settings, recreate=args.recreate)


def cmd_stats(args) -> None:
    store = QdrantStore(settings)
    print(json.dumps(settings.describe(), indent=2))
    print(f"\npoints in '{store.collection}' @ {store.location}: {store.count()}")
    report = settings.root / "data" / "index_report.json"
    if report.exists():
        data = json.loads(report.read_text(encoding="utf-8"))
        for key in ("by_course", "by_language", "by_section_type", "words"):
            print(f"{key}: {json.dumps(data.get(key), ensure_ascii=False)}")


def _filters(args) -> dict:
    f = {}
    if getattr(args, "course", None):
        f["course_code"] = args.course
    if getattr(args, "section_type", None):
        f["section_type"] = args.section_type
    if getattr(args, "language", None):
        f["language"] = args.language
    return f


def cmd_search(args) -> None:
    from syllabus_rag.embeddings import get_embedder
    from syllabus_rag.retrieval import Retriever

    store = QdrantStore(settings)
    retriever = Retriever(store, get_embedder(settings), settings)
    res = retriever.retrieve(
        args.query, filters=_filters(args), top_k=args.top_k, hybrid=not args.dense_only
    )
    print(f"query     : {res.query}")
    print(f"filters   : {res.filters_used or '-'}")
    print(f"candidates: {res.candidates_seen}  "
          f"embed {res.embed_ms:.0f}ms  search {res.search_ms:.0f}ms\n")
    for ch in res.chunks:
        langs = ",".join(ch.matched_languages)
        print(f"[{ch.rank}] score={ch.score:.4f} langs={langs} {ch.label}")
        print(f"    {' '.join(ch.text.split())[:220]}\n")


def cmd_ask(args) -> None:
    from syllabus_rag.rag import RagPipeline

    pipe = RagPipeline(settings)
    if args.no_rag:
        ans = pipe.answer_without_retrieval(args.query)
    else:
        ans = pipe.answer(
            args.query,
            filters=_filters(args),
            top_k=args.top_k,
            hybrid=not args.dense_only,
            fence=not args.unfenced,
        )
    print(f"\n{ans.answer}\n")
    if ans.sources:
        print("Sources")
        for i, ch in enumerate(ans.sources, start=1):
            print(f"  [S{i}] {ch.label}  (score {ch.score:.4f}, lang {ch.payload.get('language')})")
    print(
        f"\nmodel={ans.model} embedder={ans.embedder} fenced={ans.fenced} "
        f"retrieval={ans.retrieval_ms:.0f}ms generation={ans.generation_ms:.0f}ms "
        f"context={ans.context_chars}chars"
    )


def cmd_eval(args) -> None:
    from eval.evaluate import run_eval

    run_eval(settings, top_k=args.top_k, hybrid_modes=args.modes.split(","))


def main() -> None:
    p = argparse.ArgumentParser(prog="syllabus-rag", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("ingest", help="chunk, embed and upload the dataset")
    pi.add_argument("--recreate", action="store_true", default=True)
    pi.add_argument("--no-recreate", dest="recreate", action="store_false")
    pi.set_defaults(func=cmd_ingest)

    ps = sub.add_parser("search", help="retrieval only, no LLM")
    ps.add_argument("query")
    ps.add_argument("--top-k", type=int, default=None)
    ps.add_argument("--course"); ps.add_argument("--section-type"); ps.add_argument("--language")
    ps.add_argument("--dense-only", action="store_true")
    ps.set_defaults(func=cmd_search)

    pa = sub.add_parser("ask", help="full RAG answer")
    pa.add_argument("query")
    pa.add_argument("--top-k", type=int, default=None)
    pa.add_argument("--course"); pa.add_argument("--section-type"); pa.add_argument("--language")
    pa.add_argument("--dense-only", action="store_true")
    pa.add_argument("--no-rag", action="store_true", help="ask the model with no context (A/B)")
    pa.add_argument("--unfenced", action="store_true", help="disable context fencing (demo)")
    pa.set_defaults(func=cmd_ask)

    pe = sub.add_parser("eval", help="retrieval metrics against the gold set")
    pe.add_argument("--top-k", type=int, default=6)
    pe.add_argument("--modes", default="hybrid,dense")
    pe.set_defaults(func=cmd_eval)

    pt = sub.add_parser("stats", help="configuration + index statistics")
    pt.set_defaults(func=cmd_stats)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
