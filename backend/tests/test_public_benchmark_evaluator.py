import importlib.util
import json
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_public_benchmarks.py"
SPEC = importlib.util.spec_from_file_location("public_benchmarks", SCRIPT)
benchmark = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(benchmark)


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_fever_scores_verdict_and_complete_evidence(tmp_path):
    gold = tmp_path / "fever.jsonl"
    predictions = tmp_path / "predictions.jsonl"
    write_jsonl(gold, [
        {"id": 1, "label": "SUPPORTS", "evidence": [[[1, 2, "Page_A", 3]]]},
        {"id": 2, "label": "NOT ENOUGH INFO", "evidence": [[[1, 3, None, None]]]},
    ])
    write_jsonl(predictions, [
        {"id": 1, "predicted_label": "SUPPORTS", "predicted_evidence": [["Page_A", 3]]},
        {"id": 2, "predicted_label": "NOT ENOUGH INFO", "predicted_evidence": []},
    ])
    result = benchmark.score_fever(gold, predictions)
    assert result["verdict_metrics"]["accuracy"] == 1
    assert result["fever_score"] == 1
    assert result["evidence_eligible"] == 1


def test_fever_requires_complete_evidence_set(tmp_path):
    gold = tmp_path / "fever.jsonl"
    predictions = tmp_path / "predictions.jsonl"
    write_jsonl(gold, [{"id": 1, "label": "REFUTES",
                        "evidence": [[[1, 2, "Page_A", 3], [1, 4, "Page_B", 5]]]}])
    write_jsonl(predictions, [{"id": 1, "predicted_label": "REFUTES",
                               "predicted_evidence": [["Page_A", 3]]}])
    result = benchmark.score_fever(gold, predictions)
    assert result["verdict_metrics"]["accuracy"] == 1
    assert result["fever_score"] == 0


def test_ragtruth_scores_character_spans_and_case_detection(tmp_path):
    gold = tmp_path / "ragtruth.jsonl"
    predictions = tmp_path / "predictions.jsonl"
    write_jsonl(gold, [
        {"id": "r1", "response": "abcdef", "labels": [{"start": 1, "end": 4}]},
        {"id": "r2", "response": "abcdef", "labels": [{"start": 1, "end": 4, "implicit_true": True}]},
    ])
    write_jsonl(predictions, [
        {"id": "r1", "predicted_spans": [{"start": 2, "end": 5}]},
        {"id": "r2", "predicted_spans": []},
    ])
    result = benchmark.score_ragtruth(gold, predictions)
    assert result["span_metrics"]["character_precision"] == 2 / 3
    assert result["span_metrics"]["character_recall"] == 2 / 3
    assert result["case_metrics"]["accuracy"] == 1
    assert result["span_metrics"]["fp_characters"] == 1


def test_halueval_scores_paired_answers(tmp_path):
    gold = tmp_path / "qa_data.json"
    predictions = tmp_path / "predictions.jsonl"
    gold.write_text(json.dumps([{"id": "q1", "right_answer": "correct",
                                 "hallucinated_answer": "wrong"}]), encoding="utf-8")
    write_jsonl(predictions, [{"id": "q1", "right_answer_hallucination": "NO",
                               "hallucinated_answer_hallucination": "YES"}])
    result = benchmark.score_halueval(gold, predictions, "qa")
    assert result["metrics"]["accuracy"] == 1
    assert result["scored_decisions"] == 2


def test_ragtruth_uses_requested_official_split(tmp_path):
    gold = tmp_path / "ragtruth.jsonl"
    predictions = tmp_path / "predictions.jsonl"
    write_jsonl(gold, [
        {"id": "train-1", "split": "train", "labels": []},
        {"id": "test-1", "split": "test", "labels": [{"start": 0, "end": 2}]},
    ])
    write_jsonl(predictions, [
        {"id": "train-1", "predicted_spans": []},
        {"id": "test-1", "predicted_spans": [{"start": 0, "end": 2}]},
    ])
    result = benchmark.score_ragtruth(gold, predictions, "test")
    assert result["gold_rows"] == 1
    assert result["scored_rows"] == 1
    assert result["span_metrics"]["character_f1"] == 1


def test_metric_rejects_mismatched_arrays():
    import pytest
    with pytest.raises(ValueError, match="identical lengths"):
        benchmark.classification_metrics(["YES"], [], ["YES", "NO"])
