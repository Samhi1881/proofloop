"""Evaluate adjudicated ProofLoop claim-verification JSONL labels.

Uses only Python's standard library. This script does not infer labels or
calculate statistical confidence intervals; it reports transparent counts,
per-class precision/recall/F1, macro-F1, accuracy and retrieval Recall@k.
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

LABELS = ["SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE"]


def safeDivide(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def evaluate(rows):
    confusion = {gold: Counter() for gold in LABELS}
    byGroup = defaultdict(list)
    retrievalHits = Counter()
    retrievalTotals = Counter()
    scored = 0
    excluded = 0

    for row in rows:
        if row.get("adjudicated") is False:
            excluded += 1
            continue
        gold = row.get("gold_verdict")
        predicted = row.get("predicted_verdict")
        if gold not in LABELS or predicted not in LABELS:
            raise ValueError("Every scored row needs valid gold_verdict and predicted_verdict labels.")
        confusion[gold][predicted] += 1
        scored += 1
        group = row.get("language_pair") or "unspecified"
        byGroup[group].append((gold, predicted))
        relevant = set(row.get("relevant_source_ids") or [])
        retrieved = row.get("retrieved_source_ids") or []
        if relevant:
            retrievalTotals[group] += 1
            if relevant.intersection(retrieved):
                retrievalHits[group] += 1

    perClass = {}
    f1Values = []
    correct = 0
    for label in LABELS:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in LABELS if other != label)
        fn = sum(confusion[label][other] for other in LABELS if other != label)
        precision = safeDivide(tp, tp + fp)
        recall = safeDivide(tp, tp + fn)
        f1 = safeDivide(2 * precision * recall, precision + recall)
        perClass[label] = {"support": sum(confusion[label].values()), "precision": precision, "recall": recall, "f1": f1}
        f1Values.append(f1)
        correct += tp

    perLanguage = {}
    for group, values in byGroup.items():
        count = len(values)
        hits = sum(1 for gold, predicted in values if gold == predicted)
        perLanguage[group] = {"count": count, "accuracy": safeDivide(hits, count)}
        if retrievalTotals[group]:
            perLanguage[group]["retrieval_recall_at_k"] = safeDivide(retrievalHits[group], retrievalTotals[group])

    return {
        "scored_count": scored,
        "excluded_unadjudicated_count": excluded,
        "accuracy": safeDivide(correct, scored),
        "macro_f1": safeDivide(sum(f1Values), len(f1Values)),
        "per_class": perClass,
        "per_language_pair": perLanguage,
        "confusion_matrix": {gold: {predicted: confusion[gold][predicted] for predicted in LABELS} for gold in LABELS},
        "retrieval_recall_at_k": {group: safeDivide(retrievalHits[group], retrievalTotals[group]) for group in retrievalTotals},
        "limitations": ["No confidence intervals are computed.", "No annotation agreement is computed.", "Retrieval Recall@k uses whether at least one relevant source appears in the supplied retrieved list; trim lists to the intended k before evaluation.", "Unadjudicated rows are excluded."]
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    rows = []
    with Path(args.input).open(encoding="utf-8") as source:
        for lineNumber, line in enumerate(source, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as error:
                    raise SystemExit(f"Invalid JSON on line {lineNumber}: {error}")
    result = evaluate(rows)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
