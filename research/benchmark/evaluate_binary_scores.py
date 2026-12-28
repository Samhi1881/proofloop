"""Evaluate ranked binary hallucination scores without choosing a test threshold.

Input JSONL: example_id, gold_hallucinated (bool), score (higher means more likely
hallucinated), optional language_pair. Reports AUROC, average precision and a
validation-supplied threshold's precision/recall/F1. Standard library only.
"""
import argparse
import json
from pathlib import Path


def safeDivide(a, b):
    return a / b if b else 0.0


def evaluate(rows, threshold=None):
    if not rows:
        raise ValueError("No rows supplied.")
    for row in rows:
        if not isinstance(row.get("gold_hallucinated"), bool) or not isinstance(row.get("score"), (int, float)):
            raise ValueError("Each row needs boolean gold_hallucinated and numeric score.")
    positives = sum(row["gold_hallucinated"] for row in rows)
    negatives = len(rows) - positives
    if not positives or not negatives:
        raise ValueError("AUROC and average precision require both positive and negative examples.")
    ordered = sorted(rows, key=lambda row: row["score"], reverse=True)
    averagePrecision = 0.0
    truePositives = 0
    for index, row in enumerate(ordered, 1):
        if row["gold_hallucinated"]:
            truePositives += 1
            averagePrecision += truePositives / index
    averagePrecision /= positives
    wins = 0.0
    for positive in rows:
        if positive["gold_hallucinated"]:
            for negative in rows:
                if not negative["gold_hallucinated"]:
                    wins += 1.0 if positive["score"] > negative["score"] else 0.5 if positive["score"] == negative["score"] else 0.0
    result = {"n": len(rows), "positive_n": positives, "negative_n": negatives,
              "auroc": wins / (positives * negatives), "average_precision": averagePrecision}
    if threshold is not None:
        tp = sum(row["gold_hallucinated"] and row["score"] >= threshold for row in rows)
        fp = sum(not row["gold_hallucinated"] and row["score"] >= threshold for row in rows)
        fn = positives - tp
        precision = safeDivide(tp, tp + fp)
        recall = safeDivide(tp, tp + fn)
        result["threshold"] = threshold
        result["precision"] = precision
        result["recall"] = recall
        result["f1"] = safeDivide(2 * precision * recall, precision + recall)
    groups = sorted(set(row.get("language_pair", "unspecified") for row in rows))
    result["per_language_pair_n"] = {group: sum(row.get("language_pair", "unspecified") == group for row in rows) for group in groups}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    parser.add_argument("--threshold", type=float)
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    result = evaluate(rows, args.threshold)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + chr(10), encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
