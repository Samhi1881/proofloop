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
