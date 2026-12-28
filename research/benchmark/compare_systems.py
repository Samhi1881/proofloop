"""Paired comparison of baseline predictions on a shared adjudicated claim set.

Input JSONL rows contain: example_id, gold_verdict, predictions mapping
system_id -> {verdict, latency_ms?, cost_usd?, retrieved_passage_ids?},
relevant_passage_ids, adjudicated. No model calls are made by this script.
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

LABELS = ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE")


def safeDivide(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def macroF1(rows, systemId):
    values = []
    for label in LABELS:
        tp = sum(1 for row in rows if row["gold_verdict"] == label and row["predictions"][systemId]["verdict"] == label)
        fp = sum(1 for row in rows if row["gold_verdict"] != label and row["predictions"][systemId]["verdict"] == label)
        fn = sum(1 for row in rows if row["gold_verdict"] == label and row["predictions"][systemId]["verdict"] != label)
        precision = safeDivide(tp, tp + fp)
        recall = safeDivide(tp, tp + fn)
        values.append(safeDivide(2 * precision * recall, precision + recall))
    return sum(values) / len(values)


def retrievalMetrics(row, systemId, k=5):
    relevant = set(row.get("relevant_passage_ids") or [])
    retrieved = (row.get("predictions", {}).get(systemId, {}).get("retrieved_passage_ids") or [])[:k]
    if not relevant:
        return None
    hits = [index for index, item in enumerate(retrieved, 1) if item in relevant]
    recall = len(set(retrieved).intersection(relevant)) / len(relevant)
    reciprocalRank = 1 / hits[0] if hits else 0.0
    dcg = sum(1 / __import__("math").log2(rank + 1) for rank in hits)
    idealCount = min(len(relevant), k)
    ideal = sum(1 / __import__("math").log2(rank + 1) for rank in range(1, idealCount + 1))
    return {"recall": recall, "mrr": reciprocalRank, "ndcg": safeDivide(dcg, ideal)}


def bootstrapAccuracyDifference(rows, systemA, systemB, iterations=2000, seed=17):
    rng = random.Random(seed)
    differences = []
    count = len(rows)
    for _ in range(iterations):
        sample = [rows[rng.randrange(count)] for _ in range(count)]
        scoreA = safeDivide(sum(row["gold_verdict"] == row["predictions"][systemA]["verdict"] for row in sample), count)
        scoreB = safeDivide(sum(row["gold_verdict"] == row["predictions"][systemB]["verdict"] for row in sample), count)
        differences.append(scoreA - scoreB)
    differences.sort()
    return {"mean_difference": sum(differences) / iterations,
            "ci95_low": differences[int(0.025 * iterations)],
            "ci95_high": differences[min(iterations - 1, int(0.975 * iterations))],
            "iterations": iterations, "seed": seed}


def evaluate(rows, bootstrapIterations=2000):
    scored = [row for row in rows if row.get("adjudicated") is not False]
    if not scored:
        raise ValueError("No adjudicated rows available.")
    for row in scored:
        if row.get("gold_verdict") not in LABELS:
            raise ValueError("Invalid or missing gold_verdict.")
        if not row.get("example_id"):
            raise ValueError("Every row requires a stable example_id.")
    systemIds = sorted(set.intersection(*(set(row.get("predictions", {})) for row in scored)))
    if len(systemIds) < 2:
        raise ValueError("At least two systems must predict every scored example.")
    for row in scored:
        for systemId in systemIds:
            verdict = row["predictions"][systemId].get("verdict")
            if verdict not in LABELS:
                raise ValueError("Every system needs a valid verdict for every scored example.")

    results = {}
    for systemId in systemIds:
        predictions = [row["predictions"][systemId]["verdict"] for row in scored]
        correct = sum(row["gold_verdict"] == prediction for row, prediction in zip(scored, predictions))
        latencies = [row["predictions"][systemId]["latency_ms"] for row in scored if row["predictions"][systemId].get("latency_ms") is not None]
        costs = [row["predictions"][systemId]["cost_usd"] for row in scored if row["predictions"][systemId].get("cost_usd") is not None]
        retrieval = [retrievalMetrics(row, systemId) for row in scored]
        retrieval = [item for item in retrieval if item is not None]
        results[systemId] = {
            "n": len(scored), "accuracy": correct / len(scored), "macro_f1": macroF1(scored, systemId),
            "mean_latency_ms": safeDivide(sum(latencies), len(latencies)) if latencies else None,
            "mean_cost_usd": safeDivide(sum(costs), len(costs)) if costs else None,
            "retrieval_judged_n": len(retrieval),
            "recall_at_5": safeDivide(sum(item["recall"] for item in retrieval), len(retrieval)) if retrieval else None,
            "mrr_at_5": safeDivide(sum(item["mrr"] for item in retrieval), len(retrieval)) if retrieval else None,
            "ndcg_at_5": safeDivide(sum(item["ndcg"] for item in retrieval), len(retrieval)) if retrieval else None,
            "per_language_pair": {}
        }
        groups = sorted(set(row.get("language_pair") or "unspecified" for row in scored))
        for group in groups:
            subset = [row for row in scored if (row.get("language_pair") or "unspecified") == group]
            results[systemId]["per_language_pair"][group] = {
                "n": len(subset),
                "accuracy": safeDivide(sum(row["gold_verdict"] == row["predictions"][systemId]["verdict"] for row in subset), len(subset))
            }

    proofloopId = "proofloop"
    comparisons = {}
    if proofloopId in systemIds:
        for systemId in systemIds:
            if systemId != proofloopId:
                comparisons[systemId] = bootstrapAccuracyDifference(scored, proofloopId, systemId, bootstrapIterations)
    return {"scored_n": len(scored), "excluded_unadjudicated_n": len(rows) - len(scored),
            "systems": results, "proofloop_accuracy_difference_vs_baselines": comparisons,
            "notes": ["All systems are scored only on the intersection of examples with predictions from every system.",
                      "Bootstrap intervals are paired row-resampling intervals for accuracy difference, not proof of causality.",
                      "Missing latency, cost or retrieval judgements are reported as null/not available.",
                      "Do not compare results across incompatible datasets or task definitions."]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    parser.add_argument("--bootstrap-iterations", type=int, default=2000)
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    result = evaluate(rows, args.bootstrap_iterations)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
