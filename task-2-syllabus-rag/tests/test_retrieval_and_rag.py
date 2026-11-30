"""Retrieval post-processing and prompt assembly.

Integration tests: they run against whatever collection is currently indexed,
and skip if there is none. With EMBEDDINGS_PROVIDER=hashing and
QDRANT_MODE=local they need no credentials and no server.
"""
import pytest

from syllabus_rag.config import settings
from syllabus_rag.rag import build_context
from syllabus_rag.retrieval import Retriever
from syllabus_rag.vectordb import QdrantStore, point_id


@pytest.fixture(scope="module")
def retriever():
    """Skip rather than error when there is nothing to talk to, so the suite
    is runnable on a machine with no Qdrant server and no index."""
    try:
        store = QdrantStore(settings)
        count = store.count()
    except Exception as exc:
        pytest.skip(f"no reachable Qdrant ({type(exc).__name__}) - start it or set QDRANT_MODE=local")
    if count == 0:
        pytest.skip("empty collection - run `cli ingest` first")
    from syllabus_rag.embeddings import get_embedder

    try:
        embedder = get_embedder(settings)
    except Exception as exc:
        pytest.skip(f"no embedder configured ({exc})")
    return Retriever(store, embedder, settings)


def test_point_ids_are_deterministic():
    assert point_id("PLS120::abc") == point_id("PLS120::abc")
    assert point_id("PLS120::abc") != point_id("PLS120::abd")


def test_retrieve_fills_the_context_window(retriever):
    res = retriever.retrieve("attendance policy", top_k=6)
    assert len(res.chunks) == 6
    assert [c.rank for c in res.chunks] == [1, 2, 3, 4, 5, 6]
    assert res.candidates_seen >= len(res.chunks)


def test_scores_are_monotonically_non_increasing(retriever):
    res = retriever.retrieve("grading weights", top_k=8)
    scores = [c.score for c in res.chunks]
    assert scores == sorted(scores, reverse=True)


def test_naming_one_course_applies_a_filter(retriever):
    res = retriever.retrieve("How much is the final worth in PLS 120?", top_k=5)
    assert res.filters_used.get("course_code") == "PLS 120"
    assert {c.payload["course_code"] for c in res.chunks} == {"PLS 120"}


def test_naming_two_courses_searches_everything(retriever):
    res = retriever.retrieve("Compare PLS 120 and PHYS 421 grading", top_k=5)
    assert "course_code" not in res.filters_used


def test_unknown_course_code_is_not_used_as_a_filter(retriever):
    res = retriever.retrieve("What about MATH 999?", top_k=3)
    assert "course_code" not in res.filters_used


def test_translation_pairs_never_occupy_two_slots(retriever):
    res = retriever.retrieve("эссе Turnitin deadline essay", top_k=8)
    ids = [c.payload["source_chunk_id"] for c in res.chunks]
    assert len(ids) == len(set(ids))


def test_diversity_cap_shapes_the_leading_slots(retriever):
    res = retriever.retrieve("Which courses allow generative AI?", top_k=8)
    lead = res.chunks[: settings.max_chunks_per_doc * 2]
    docs = [c.payload.get("translation_of") or c.payload["doc_id"] for c in lead]
    assert len(set(docs)) > 1, "leading slots came from a single document"


def test_hybrid_reports_a_true_cosine_for_calibration(retriever):
    res = retriever.retrieve("attendance", top_k=4, hybrid=True)
    assert 0.0 <= res.dense_top_score <= 1.0


def test_fencing_wraps_every_passage_in_a_single_nonce(retriever):
    res = retriever.retrieve("plagiarism", top_k=3)
    context, nonce = build_context(res.chunks, fence=True)
    assert context.count(f"<<<DOC_{nonce}>>>") == len(res.chunks)
    assert context.count(f"<<<END_{nonce}>>>") == len(res.chunks)
    for i in range(1, len(res.chunks) + 1):
        assert f"[S{i}]" in context


def test_the_fence_nonce_changes_every_request(retriever):
    res = retriever.retrieve("plagiarism", top_k=2)
    _, n1 = build_context(res.chunks, fence=True)
    _, n2 = build_context(res.chunks, fence=True)
    assert n1 != n2, "a fixed delimiter could be forged by document text"


def test_unfenced_context_omits_the_delimiters(retriever):
    res = retriever.retrieve("plagiarism", top_k=2)
    context, _ = build_context(res.chunks, fence=False)
    assert "<<<DOC_" not in context


def test_ai_directed_chunks_are_marked_in_the_context_header(retriever):
    res = retriever.retrieve(
        "What does the PLS 120 debate assignment tell the AI to do?", top_k=8
    )
    flagged = [c for c in res.chunks if c.payload.get("contains_llm_prompt")]
    if not flagged:
        pytest.skip("the flagged chunks did not rank in the top_k for this embedder")
    context, _ = build_context(res.chunks, fence=True)
    assert "CONTAINS TEXT ADDRESSED TO AN AI MODEL" in context


def test_offline_pipeline_answers_and_cites(retriever):
    """Reuses the fixture's store on purpose: embedded Qdrant takes an
    exclusive lock on its storage folder, so a second client in the same
    process fails. Docker mode has no such limit."""
    if settings.llm_provider != "offline":
        pytest.skip("offline-specific behaviour")
    from syllabus_rag.rag import RagPipeline

    pipe = RagPipeline(
        settings, store=retriever.store, embedder=retriever.embedder
    )
    ans = pipe.answer("attendance policy", top_k=4)
    assert ans.sources and "[S1]" in ans.answer
    assert ans.retrieval_ms > 0
