"""Measure agreement between two reviewers on the same claim-evidence cases.

Input JSON: {"annotations": [{"case_id": "...", "reviewer_id": "...",
"verdict": "SUPPORTED|CONTRADICTED|INSUFFICIENT_EVIDENCE"}, ...]}
Each case_id must have exactly two distinct reviewers.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

LABELS = ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE")


def load_pairs(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    annotations = payload.get("annotations") if isinstance(payload, dict) else None
    if not isinstance(annotations, list) or not annotations:
        raise ValueError("Dataset must contain a non-empty annotations array.")
    grouped = defaultdict(list)
    for index, item in enumerate(annotations):
        if not isinstance(item, dict):
            raise ValueError(f"Annotation {index} must be an object.")
        for field in ("case_id", "reviewer_id", "verdict"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"Annotation {index} needs non-empty {field}.")
        if item["verdict"] not in LABELS:
            raise ValueError(f"Annotation {index} has invalid verdict.")
        grouped[item["case_id"]].append(item)
    pairs = []
    for case_id, items in grouped.items():
        if len(items) != 2:
            raise ValueError(f"Case {case_id} must have exactly two annotations.")
        if items[0]["reviewer_id"] == items[1]["reviewer_id"]:
            raise ValueError(f"Case {case_id} must have two distinct reviewers.")
        pairs.append((items[0]["verdict"], items[1]["verdict"]))
    return pairs


def score(pairs):
    count = len(pairs)
    matrix = {a: {b: 0 for b in LABELS} for a in LABELS}
    for left, right in pairs:
        matrix[left][right] += 1
    observed = sum(matrix[label][label] for label in LABELS) / count
    left_counts = {label: sum(matrix[label].values()) for label in LABELS}
    right_counts = {label: sum(matrix[other][label] for other in LABELS) for label in LABELS}
    expected = sum(left_counts[label] * right_counts[label] for label in LABELS) / (count * count)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    return {
        "double_annotated_case_count": count,
        "observed_agreement": round(observed, 4),
        "cohen_kappa": round(kappa, 4) if kappa is not None else None,
        "cohen_kappa_note": "Undefined when expected agreement is 1.0.",
        "confusion_matrix_reviewer_1_rows_reviewer_2_columns": matrix
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        pairs = load_pairs(args.dataset)
    except (ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    result = score(pairs)
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
