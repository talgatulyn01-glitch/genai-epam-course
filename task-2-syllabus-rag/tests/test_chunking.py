"""Chunking, annotation propagation, and translation alignment."""
import pytest

from syllabus_rag.chunking import chunk_document, infer_section_type, load_corpus
from syllabus_rag.config import settings

RAW = settings.raw_dir
pytestmark = pytest.mark.skipif(
    not list(RAW.glob("*.md")),
    reason="run `python -m scripts.convert_sources` first",
)


@pytest.fixture(scope="module")
def corpus():
    return load_corpus(RAW, settings.chunk_words, settings.chunk_overlap_words)


def test_corpus_covers_every_document(corpus):
    assert {c.doc_id for c in corpus} == {
        "CSCI408", "PHYS421", "PLS120", "KAZ378", "KAZ378_en",
        "DERIVED_term_dates", "DERIVED_grade_scales",
    }


def test_every_chunk_carries_its_annotations(corpus):
    for c in corpus:
        assert c.chunk_id and c.source_chunk_id and c.text.strip()
        assert c.section_type and c.section_heading
        assert c.language in {"en", "kk", "en-translation"}
        assert c.word_count == len(c.text.split())


def test_embed_text_prepends_a_provenance_header(corpus):
    c = next(c for c in corpus if c.course_code == "PLS 120")
    assert c.embed_text.startswith("Course: PLS 120")
    assert f"Section: {c.section_heading}" in c.embed_text
    # the display text stays clean, so citations quote the document not the header
    assert "Course: PLS 120" not in c.text


def test_translation_pairs_share_a_source_chunk_id(corpus):
    kk = {c.source_chunk_id for c in corpus if c.doc_id == "KAZ378"}
    en = {c.source_chunk_id for c in corpus if c.doc_id == "KAZ378_en"}
    assert kk & en, "no aligned pairs between the Kazakh source and its translation"


def test_the_embedded_llm_prompt_is_flagged(corpus):
    flagged = [c for c in corpus if c.contains_llm_prompt]
    assert flagged, "PLS 120's embedded LLM prompt must be flagged"
    assert all(c.doc_id == "PLS120" for c in flagged)


def test_chunks_respect_the_word_budget(corpus):
    # a single unsplittable line may exceed it; the packer must not run away
    assert max(c.word_count for c in corpus) <= settings.chunk_words * 2


def test_overlap_keeps_multi_part_sections_contiguous():
    chunks = chunk_document(RAW / "PLS120.md", chunk_words=60, overlap_words=20)
    multi = [c for c in chunks if c.n_parts > 1]
    assert multi and {c.part for c in multi if c.n_parts > 1} >= {0, 1}


@pytest.mark.parametrize(
    "heading,expected",
    [
        ("Grading breakdown", "assessment"),
        ("Attendance policy", "attendance_policy"),
        ("Generative AI policy", "ai_policy"),
        ("Сабаққа қатысу және белсенділік (10%)", "attendance_policy"),
        ("Something unrelated", "other"),
    ],
)
def test_section_type_heuristics(heading, expected):
    assert infer_section_type(heading) == expected
