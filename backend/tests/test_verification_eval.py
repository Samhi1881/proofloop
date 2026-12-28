import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluate_verification import LABELS, load_cases, score


def test_verification_metrics_and_confusion_matrix():
    cases = [
        {"claim":"Claim A", "evidence":"Evidence A", "gold_verdict":"SUPPORTED", "predicted_verdict":"SUPPORTED", "evidence_cited":True},
        {"claim":"Claim B", "evidence":"Evidence B", "gold_verdict":"CONTRADICTED", "predicted_verdict":"SUPPORTED", "evidence_cited":True},
        {"claim":"Claim C", "evidence":"Evidence C", "gold_verdict":"INSUFFICIENT_EVIDENCE", "predicted_verdict":"INSUFFICIENT_EVIDENCE", "evidence_cited":False}
    ]
    result = score(cases)
    assert result["case_count"] == 3
    assert result["accuracy"] == round(2 / 3, 4)
    assert result["confusion_matrix_gold_rows_predicted_columns"]["CONTRADICTED"]["SUPPORTED"] == 1
    assert result["evidence_citation_rate"] == round(2 / 3, 4)
    assert set(result["per_class"]) == set(LABELS)


def test_verification_dataset_rejects_unknown_label(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"cases":[
        {"claim":"A", "evidence":"B", "gold_verdict":"MAYBE", "predicted_verdict":"SUPPORTED"}
    ]}), encoding="utf-8")
    try:
        load_cases(path)
        assert False, "Expected invalid label to be rejected"
    except ValueError as error:
        assert "gold_verdict" in str(error)


def test_abstention_metrics_use_correct_denominators():
    cases = [
        {"claim":"A", "evidence":"E", "gold_verdict":"SUPPORTED", "predicted_verdict":"SUPPORTED"},
        {"claim":"B", "evidence":"E", "gold_verdict":"CONTRADICTED", "predicted_verdict":"INSUFFICIENT_EVIDENCE"},
        {"claim":"C", "evidence":"E", "gold_verdict":"INSUFFICIENT_EVIDENCE", "predicted_verdict":"SUPPORTED"},
        {"claim":"D", "evidence":"E", "gold_verdict":"INSUFFICIENT_EVIDENCE", "predicted_verdict":"INSUFFICIENT_EVIDENCE"}
    ]
    result = score(cases)
    assert result["decision_coverage"] == 0.5
    assert result["abstention_rate"] == 0.5
    assert result["selective_accuracy"] == 0.5
    assert result["insufficient_evidence_gold_support"] == 2
    assert result["false_definitive_rate_on_insufficient_evidence"] == 0.5


def test_verification_metrics_handle_all_abstentions():
    cases = [
        {"claim":"A", "evidence":"E", "gold_verdict":"SUPPORTED", "predicted_verdict":"INSUFFICIENT_EVIDENCE"},
        {"claim":"B", "evidence":"E", "gold_verdict":"CONTRADICTED", "predicted_verdict":"INSUFFICIENT_EVIDENCE"}
    ]
    result = score(cases)
    assert result["decision_coverage"] == 0.0
    assert result["abstention_rate"] == 1.0
    assert result["selective_accuracy"] is None


def test_false_definitive_rate_is_undefined_without_insufficient_gold_cases():
    cases = [{"claim":"A", "evidence":"E", "gold_verdict":"SUPPORTED", "predicted_verdict":"SUPPORTED"}]
    assert score(cases)["false_definitive_rate_on_insufficient_evidence"] is None


def test_human_benchmark_mode_requires_adjudication_provenance(tmp_path):
    path = tmp_path / "human.json"
    base = {
        "claim": "Claim A",
        "evidence": "Evidence A",
        "gold_verdict": "SUPPORTED",
        "predicted_verdict": "SUPPORTED",
        "evidence_cited": True,
        "annotation_status": "ADJUDICATED",
        "source_id": "source-1",
        "annotator_id": "reviewer-1",
        "annotated_at": "2026-12-28T10:00:00Z",
        "adjudication_rationale": "The passage directly supports the claim."
    }
    payload = {"dataset": {"name": "pilot", "version": "1.0"}, "cases": [base]}
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert len(load_cases(path, require_human_labels=True)) == 1

    payload["cases"][0]["annotation_status"] = "DRAFT"
    path.write_text(json.dumps(payload), encoding="utf-8")
    try:
        load_cases(path, require_human_labels=True)
        assert False, "Expected non-adjudicated case to be rejected"
    except ValueError as error:
        assert "ADJUDICATED" in str(error)


def test_human_benchmark_mode_requires_dataset_metadata(tmp_path):
    path = tmp_path / "human.json"
    path.write_text(json.dumps({"cases": [{
        "claim": "A", "evidence": "E",
        "gold_verdict": "SUPPORTED", "predicted_verdict": "SUPPORTED"
    }]}), encoding="utf-8")
    try:
        load_cases(path, require_human_labels=True)
        assert False, "Expected missing metadata to be rejected"
    except ValueError as error:
        assert "metadata" in str(error)


def test_verification_metrics_are_stratified_by_language_and_evidence_type():
    cases = [
        {"claim": "A", "evidence": "E", "gold_verdict": "SUPPORTED", "predicted_verdict": "SUPPORTED", "language": "English", "evidence_type": "official"},
        {"claim": "B", "evidence": "E", "gold_verdict": "CONTRADICTED", "predicted_verdict": "INSUFFICIENT_EVIDENCE", "language": "English", "evidence_type": "official"},
        {"claim": "C", "evidence": "E", "gold_verdict": "SUPPORTED", "predicted_verdict": "SUPPORTED", "language": "Hindi", "evidence_type": "community"}
    ]
    result = score(cases)
    by_language = result["stratified_metrics"]["language"]
    assert by_language["English"]["case_count"] == 2
    assert by_language["English"]["accuracy"] == 0.5
    assert by_language["Hindi"]["accuracy"] == 1.0
    by_evidence = result["stratified_metrics"]["evidence_type"]
    assert by_evidence["official"]["case_count"] == 2
    assert by_evidence["community"]["case_count"] == 1


def test_missing_stratification_metadata_is_grouped_as_unspecified():
    cases = [{"claim": "A", "evidence": "E", "gold_verdict": "SUPPORTED", "predicted_verdict": "SUPPORTED"}]
    result = score(cases)
    assert result["stratified_metrics"]["language"]["UNSPECIFIED"]["case_count"] == 1
    assert result["stratified_metrics"]["evidence_type"]["UNSPECIFIED"]["case_count"] == 1
