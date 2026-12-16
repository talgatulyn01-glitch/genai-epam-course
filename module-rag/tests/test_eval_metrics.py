"""Unit tests for the evaluation harness's metric formulas and perturbations."""
import math

from evaluation import metrics as M
from evaluation.perturb import noisy, typos, variant


def test_normalize_unifies_dashes_quotes_space_and_case():
    assert M.normalize("Мин. 250 – макс.  300\n сөз") == "мин. 250 - макс. 300 сөз"
    assert M.normalize("student’s  “A”") == "student's \"a\""
    assert M.normalize("● Email: X") == "email: x"


def test_item_coverage_uses_alternatives_and_first_rank():
    ev = [["alpha"], ["beta", "бета"]]
    chunks = ["nothing", "has Бета here", "alpha and beta"]
    assert M.item_coverage(ev, chunks) == [3, 2]


def test_retrieval_scores_full_and_partial():
    ev = [["a1"], ["b1"]]
    s = M.retrieval_scores(ev, ["x", "a1", "y", "b1"], k=4)
    assert s["recall"] == 1.0 and s["hit"] == 1.0
    assert s["rr"] == 0.5
    assert s["precision"] == 0.5
    # gains at ranks 2 and 4; ideal = ranks 1 and 2
    dcg = 1 / math.log2(3) + 1 / math.log2(5)
    idcg = 1 / math.log2(2) + 1 / math.log2(3)
    assert abs(s["ndcg"] - dcg / idcg) < 1e-9

    s3 = M.retrieval_scores(ev, ["x", "a1", "y", "b1"], k=3)
    assert s3["recall"] == 0.5 and s3["missing_items"] == [1]


def test_retrieval_scores_miss():
    s = M.retrieval_scores([["zzz"]], ["a", "b"], k=2)
    assert s["recall"] == 0.0 and s["rr"] == 0.0 and s["ndcg"] == 0.0 and s["first_relevant_rank"] is None


def test_chunk_covering_two_items_counts_once_for_ndcg():
    s = M.retrieval_scores([["a"], ["b"]], ["a b", "c"], k=2)
    assert s["recall"] == 1.0
    assert s["ndcg"] < 1.0  # ideal would place them in two top slots


def test_doc_hit_with_alias():
    assert M.doc_hit(["KAZ378"], ["KAZ378_en"], {"KAZ378_en": "KAZ378"}) == 1.0
    assert M.doc_hit([], ["X"], {}) is None


def test_key_fact_match_and_forbidden():
    assert M.key_fact_match("Due 24:00, grace to 08:00", [["24"], ["08"]]) == 1.0
    assert M.key_fact_match("Due 24:00", [["24"], ["08"]]) == 0.0
    assert M.key_fact_match("x", []) is None
    assert M.forbidden_hit("... [Exchange 1 of 3] ...", ["[Exchange 1 of 3]"])


def test_percentile():
    assert M.percentile([1, 2, 3, 4], 50) == 2.5
    assert M.percentile([5], 95) == 5
    assert M.percentile([], 50) is None


def test_perturbations_are_deterministic_and_change_text():
    q = {"id": "q01", "question": "How much is the final exam worth in PLS 120?", "paraphrase": "p"}
    assert typos("q01", q["question"], 42) == typos("q01", q["question"], 42)
    assert typos("q01", q["question"], 42) != q["question"]
    assert "PLS 120" in typos("q01", q["question"], 42) or "120" in typos("q01", q["question"], 42)
    assert noisy("q01", q["question"], 42) == noisy("q01", q["question"], 42)
    assert variant(q, "paraphrase", 42) == "p"
    assert variant(q, "original", 42) == q["question"]


# --------------------------------------------- iteration-2 retrieval helpers
from syllabus_rag.llm import LLMClient  # noqa: E402
from syllabus_rag.query_rewrite import rewrite_queries  # noqa: E402
from syllabus_rag.retrieval import rrf_fuse  # noqa: E402


class _P:
    def __init__(self, pid):
        self.id, self.score, self.payload = pid, 0.0, {"doc_id": pid}


def test_rrf_fuse_rewards_agreement_and_is_deterministic():
    a = [_P("x"), _P("y"), _P("z")]
    b = [_P("y"), _P("w")]
    fused = rrf_fuse([a, b])
    assert [p.id for p in fused][0] == "y"          # in both lists
    assert {p.id for p in fused} == {"x", "y", "z", "w"}
    assert [p.id for p in rrf_fuse([a, b])] == [p.id for p in fused]


class _FakeLLM(LLMClient):
    def __init__(self, reply):
        self.reply = reply

    def chat(self, messages):
        return self.reply


def test_rewrite_queries_parses_dedupes_and_fails_safe():
    llm = _FakeLLM('Sure: {"queries": ["KAZ 378 essay deadline", "kaz 378 essay deadline", "PLS 120 posts"]}')
    assert rewrite_queries(llm, "when is the essay due") == ["KAZ 378 essay deadline", "PLS 120 posts"]
    assert rewrite_queries(_FakeLLM("not json"), "q") == []
    assert rewrite_queries(_FakeLLM('{"queries": ["same question"]}'), "Same question") == []


def test_weighted_rrf_lets_the_original_query_dominate():
    orig = [_P("o1"), _P("o2")]
    sub1 = [_P("s"), _P("o2")]
    sub2 = [_P("s"), _P("x")]
    assert [p.id for p in rrf_fuse([orig, sub1, sub2])][0] == "s"           # plain RRF
    assert [p.id for p in rrf_fuse([orig, sub1, sub2], weights=[3, 1, 1])][0] == "o2"
    assert [p.id for p in rrf_fuse([orig, sub1])] == [p.id for p in rrf_fuse([orig, sub1], weights=[1, 1])]
