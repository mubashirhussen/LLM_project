import pytest

from app.evaluation.answer_metrics import (
    score_answer_relevance,
    score_citation_accuracy,
    score_completeness,
    score_faithfulness,
)
from app.evaluation.retrieval_metrics import (
    hit_rate_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from app.evaluation.run import run_evaluation


def test_retrieval_metrics_and_edge_cases():
    ret = ["c1", "c1", "c2", "c3"]
    rel = {"c2", "c4"}

    assert precision_at_k(ret, rel, k=2) == 0.5
    assert recall_at_k(ret, rel, k=2) == 0.5
    assert reciprocal_rank(ret, rel) == 0.5
    assert hit_rate_at_k(ret, rel, k=2) == 1.0

    # Empty retrieval & no relevant chunks
    assert precision_at_k([], rel, k=3) == 0.0
    assert recall_at_k([], set(), k=3) == 1.0
    assert reciprocal_rank([], rel) == 0.0

    with pytest.raises(ValueError):
        precision_at_k(ret, rel, k=0)


def test_answer_quality_metrics():
    ans = "Duplicate charges are refunded within 3–5 business days [refund_policy#1]."
    assert score_answer_relevance("What is the refund timeline?", ans) > 0.0
    assert score_completeness(ans, ["3–5 business days", "refunded"]) == 1.0
    assert score_faithfulness(ans, ["Duplicate charges are refunded within 3–5 business days."]) > 0.5
    assert score_citation_accuracy(ans, {"refund_policy#1"}) == 1.0
    assert score_citation_accuracy("No citation [fake_id]", {"refund_policy#1"}) == 0.0


def test_run_evaluation_generates_reports(tmp_path):
    report = run_evaluation(output_dir=tmp_path, k_values=[1, 3])
    assert report.total_questions == 5
    assert (tmp_path / "latest_report.json").exists()
    assert (tmp_path / "latest_report.csv").exists()
