"""Score saved verifier predictions against human-adjudicated claim/evidence labels.

This evaluates labelled predictions; it does not call a model or establish
verification quality beyond the supplied dataset.
"""
import argparse
import json
from pathlib import Path

LABELS = ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE")


def load_cases(path, require_human_labels=False):
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload.get("cases") if isinstance(payload, dict) else None
    if require_human_labels:
        metadata = payload.get("dataset") if isinstance(payload, dict) else None
        if not isinstance(metadata, dict):
            raise ValueError("Human benchmark mode requires a dataset metadata object.")
        for field in ("name", "version"):
            if not isinstance(metadata.get(field), str) or not metadata[field].strip():
                raise ValueError(f"Human benchmark metadata needs non-empty {field}.")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Dataset must contain a non-empty cases array.")
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise ValueError(f"Case {index} must be an object.")
        for field in ("claim", "evidence", "gold_verdict", "predicted_verdict"):
            if not isinstance(case.get(field), str) or not case[field].strip():
                raise ValueError(f"Case {index} needs non-empty {field}.")
        if case["gold_verdict"] not in LABELS:
            raise ValueError(f"Case {index} has invalid gold_verdict.")
        if case["predicted_verdict"] not in LABELS:
            raise ValueError(f"Case {index} has invalid predicted_verdict.")
        if not isinstance(case.get("evidence_cited", False), bool):
            raise ValueError(f"Case {index} evidence_cited must be boolean.")
        if require_human_labels:
            if case.get("annotation_status") != "ADJUDICATED":
                raise ValueError(f"Case {index} must have annotation_status ADJUDICATED.")
            for field in ("source_id", "annotator_id", "annotated_at", "adjudication_rationale"):
                if not isinstance(case.get(field), str) or not case[field].strip():
                    raise ValueError(f"Case {index} needs non-empty {field} for human benchmark mode.")
    return cases


def _score_core(cases):
    if not cases:
        raise ValueError("Cannot score an empty case group.")
    matrix = {gold: {pred: 0 for pred in LABELS} for gold in LABELS}
    for case in cases:
        matrix[case["gold_verdict"]][case["predicted_verdict"]] += 1
    per_class = {}
    f1_values = []
    for label in LABELS:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in LABELS if other != label)
        fn = sum(matrix[label][other] for other in LABELS if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {
            "support": sum(matrix[label].values()),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4)
        }
        f1_values.append(f1)
    total = len(cases)
    accuracy = sum(matrix[label][label] for label in LABELS) / total
    cited = sum(1 for case in cases if case.get("evidence_cited", False))
    decisive = [case for case in cases if case["predicted_verdict"] != "INSUFFICIENT_EVIDENCE"]
    selective_correct = sum(1 for case in decisive if case["gold_verdict"] == case["predicted_verdict"])
    insufficient_gold_count = sum(1 for case in cases if case["gold_verdict"] == "INSUFFICIENT_EVIDENCE")
    false_definitive = sum(1 for case in cases
        if case["gold_verdict"] == "INSUFFICIENT_EVIDENCE"
        and case["predicted_verdict"] != "INSUFFICIENT_EVIDENCE")
    return {
        "case_count": total,
        "accuracy": round(accuracy, 4),
        "macro_f1": round(sum(f1_values) / len(f1_values), 4),
        "evidence_citation_rate": round(cited / total, 4),
        "decision_coverage": round(len(decisive) / total, 4),
        "abstention_rate": round((total - len(decisive)) / total, 4),
        "selective_accuracy": round(selective_correct / len(decisive), 4) if decisive else None,
        "false_definitive_rate_on_insufficient_evidence": round(false_definitive / insufficient_gold_count, 4) if insufficient_gold_count else None,
        "insufficient_evidence_gold_support": insufficient_gold_count,
        "confusion_matrix_gold_rows_predicted_columns": matrix,
        "per_class": per_class
    }


def score(cases):
    result = _score_core(cases)
    result["stratified_metrics"] = {}
    for field in ("language", "evidence_type"):
        groups = {}
        for case in cases:
            value = case.get(field)
            if not isinstance(value, str) or not value.strip():
                value = "UNSPECIFIED"
            groups.setdefault(value, []).append(case)
        result["stratified_metrics"][field] = {
            name: _score_core(group_cases)
            for name, group_cases in sorted(groups.items())
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--require-human-labels", action="store_true", help="Require dataset provenance and adjudication metadata on every case.")
    args = parser.parse_args()
    try:
        cases = load_cases(args.dataset, require_human_labels=args.require_human_labels)
    except (ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    result = {
        "benchmark_type": "human-adjudicated verifier evaluation" if args.require_human_labels else "labelled verifier prediction evaluation",
        "human_label_requirements_enforced": args.require_human_labels,
        "metrics": score(cases)
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
