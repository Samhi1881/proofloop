import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.evaluate_annotation_agreement import load_pairs, score


def test_agreement_reports_perfect_and_partial_agreement():
    pairs = [
        ("SUPPORTED", "SUPPORTED"),
        ("CONTRADICTED", "CONTRADICTED"),
        ("INSUFFICIENT_EVIDENCE", "SUPPORTED"),
        ("SUPPORTED", "SUPPORTED")
    ]
    result = score(pairs)
    assert result["double_annotated_case_count"] == 4
    assert result["observed_agreement"] == 0.75
    assert result["cohen_kappa"] is not None


def test_agreement_is_undefined_when_expected_agreement_is_one():
    result = score([("SUPPORTED", "SUPPORTED"), ("SUPPORTED", "SUPPORTED")])
    assert result["observed_agreement"] == 1.0
    assert result["cohen_kappa"] is None


def test_loader_requires_two_distinct_reviewers(tmp_path):
    path = tmp_path / "annotations.json"
    payload = {"annotations": [
        {"case_id": "c1", "reviewer_id": "r1", "verdict": "SUPPORTED"},
        {"case_id": "c1", "reviewer_id": "r1", "verdict": "SUPPORTED"}
    ]}
    path.write_text(json.dumps(payload), encoding="utf-8")
    try:
        load_pairs(path)
        assert False, "Expected duplicate reviewer to be rejected"
    except ValueError as error:
        assert "distinct reviewers" in str(error)
