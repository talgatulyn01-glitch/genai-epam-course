"""Tokenisation, Kazakh stemming, BM25 vectors, offline embedder."""
import math

from syllabus_rag.textutil import (
    bm25_document_vector, bm25_query_vector, hashed_vector, kk_stem, term_id, tokenize,
)


def test_kazakh_inflections_share_a_stem():
    forms = ["емтихан", "емтиханға", "емтиханның", "емтихандар", "емтиханнан"]
    stems = {kk_stem(f) for f in forms}
    assert stems == {"емтихан"}, stems


def test_stemmer_leaves_short_and_latin_tokens_alone():
    for token in ["essay", "exam", "20%", "8.105", "мен"]:
        assert kk_stem(token) == token


def test_stemmer_never_shortens_below_min_stem():
    assert all(len(kk_stem(t)) >= 4 for t in ["фильмдер", "студенттер", "сабақтар"])


def test_tokenizer_keeps_numbers_and_percentages():
    toks = tokenize("Final exam: 20% due 13:30")
    assert "20%" in toks and "final" in toks


def test_term_id_is_stable_and_fits_uint32():
    a, b = term_id("емтихан"), term_id("емтихан")
    assert a == b and 0 < a <= 0xFFFFFFFF


def test_bm25_document_vector_applies_length_normalisation():
    short = bm25_document_vector("exam exam", avg_doc_len=2)
    long = bm25_document_vector("exam exam " + "filler " * 50, avg_doc_len=2)
    tid = term_id("exam")
    # same raw term frequency, but the longer document is penalised
    assert short[tid] > long[tid]


def test_bm25_query_vector_counts_terms():
    v = bm25_query_vector("exam exam policy")
    assert v[term_id("exam")] == 2.0 and v[term_id("policy")] == 1.0


def test_hashed_vector_is_unit_length_and_deterministic():
    v1 = hashed_vector("attendance policy", 256)
    v2 = hashed_vector("attendance policy", 256)
    assert v1 == v2
    assert len(v1) == 256
    assert math.isclose(sum(x * x for x in v1), 1.0, abs_tol=1e-9)


def test_hashed_vector_of_empty_text_is_zero():
    assert hashed_vector("", 64) == [0.0] * 64
