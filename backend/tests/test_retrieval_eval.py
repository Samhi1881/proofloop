from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluate_retrieval import dcg_at_k, evaluate, reciprocal_rank, build_database


def test_reciprocal_rank_uses_first_relevant_result():
    assert reciprocal_rank(["noise", "target", "other"], ["target"]) == 0.5
    assert reciprocal_rank(["noise", "other"], ["target"]) == 0.0


def test_dcg_rewards_relevant_results_higher_in_ranking():
    assert dcg_at_k(["target", "noise"], ["target"], 2) > dcg_at_k(
        ["noise", "target"], ["target"], 2
    )


def test_fixture_evaluation_returns_bounded_metrics():
    result = evaluate(build_database(), [
        {"query": "soap handwashing infection", "language": "English",
         "relevant_titles": ["Handwashing"]}
    ], k=3)
    summary = result["summary"]
    assert summary["query_count"] == 1
    assert 0.0 <= summary["mean_recall@3"] <= 1.0
    assert 0.0 <= summary["mrr"] <= 1.0
    assert 0.0 <= summary["mean_ndcg@3"] <= 1.0
    assert result["queries"][0]["ranked_titles"][0] == "Handwashing"
