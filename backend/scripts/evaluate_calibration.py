"""Fit and evaluate post-hoc temperature calibration for verifier scores.

Input is human-adjudicated validation/test data with a probability distribution for
each verdict. Fit temperature on validation only; evaluate the frozen temperature
on a separate held-out test file. This tool does not calibrate the live model.
"""
import argparse
import json
import math
from pathlib import Path

LABELS = ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE")


def load(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = payload.get("cases") if isinstance(payload, dict) else None
    if not isinstance(cases, list) or not cases:
        raise ValueError("Input must contain a non-empty cases array.")
    clean = []
    for index, case in enumerate(cases):
        if not isinstance(case, dict) or case.get("gold_verdict") not in LABELS:
            raise ValueError(f"Case {index} has an invalid gold_verdict.")
        probs = case.get("probabilities")
        if not isinstance(probs, dict) or any(label not in probs for label in LABELS):
            raise ValueError(f"Case {index} needs probabilities for all three verdicts.")
        values = [probs[label] for label in LABELS]
        if any(isinstance(value, bool) or not isinstance(value, (int, float))
               or not math.isfinite(value) or value < 0 or value > 1 for value in values):
            raise ValueError(f"Case {index} has an invalid probability.")
        if abs(sum(values) - 1.0) > 1e-4:
            raise ValueError(f"Case {index} probabilities must sum to 1.")
        clean.append({"gold": LABELS.index(case["gold_verdict"]), "probs": values})
    return clean


def softmax(logits):
    peak = max(logits)
    values = [math.exp(value - peak) for value in logits]
    total = sum(values)
    return [value / total for value in values]


def apply_temperature(probabilities, temperature):
    logits = [math.log(max(value, 1e-12)) / temperature for value in probabilities]
    return softmax(logits)


def nll(cases, temperature=1.0):
    total = 0.0
    for case in cases:
        probs = apply_temperature(case["probs"], temperature)
        total -= math.log(max(probs[case["gold"]], 1e-12))
    return total / len(cases)


def fit_temperature(cases):
    # Golden-section search over a conservative positive temperature interval.
    left, right = 0.05, 10.0
    ratio = (math.sqrt(5) - 1) / 2
    x1 = right - ratio * (right - left)
    x2 = left + ratio * (right - left)
    f1, f2 = nll(cases, x1), nll(cases, x2)
    for _ in range(100):
        if f1 > f2:
            left, x1, f1 = x1, x2, f2
            x2 = left + ratio * (right - left)
            f2 = nll(cases, x2)
        else:
            right, x2, f2 = x2, x1, f1
            x1 = right - ratio * (right - left)
            f1 = nll(cases, x1)
    return (left + right) / 2


def metrics(cases, temperature=1.0, bins=10):
    rows = []
    brier = 0.0
    for case in cases:
        probs = apply_temperature(case["probs"], temperature)
        predicted = max(range(len(probs)), key=lambda index: probs[index])
        confidence = probs[predicted]
        correct = predicted == case["gold"]
        brier += sum((probs[i] - (1.0 if i == case["gold"] else 0.0)) ** 2
                     for i in range(len(LABELS))) / len(LABELS)
        rows.append((confidence, correct))
    ece = 0.0
    for bin_index in range(bins):
        lower, upper = bin_index / bins, (bin_index + 1) / bins
        group = [row for row in rows if lower <= row[0] < upper or
                 (bin_index == bins - 1 and row[0] == 1.0)]
        if group:
            accuracy = sum(1 for row in group if row[1]) / len(group)
            confidence = sum(row[0] for row in group) / len(group)
            ece += len(group) / len(rows) * abs(accuracy - confidence)
    return {
        "case_count": len(rows),
        "negative_log_likelihood": round(nll(cases, temperature), 6),
        "multiclass_brier_score": round(brier / len(rows), 6),
        "top_label_ece_10_bins": round(ece, 6),
        "accuracy": round(sum(1 for row in rows if row[1]) / len(rows), 6),
        "mean_confidence": round(sum(row[0] for row in rows) / len(rows), 6),
        "selective": {
            str(threshold): {
                "coverage": round(sum(1 for row in rows if row[0] >= threshold) / len(rows), 6),
                "accuracy": (round(sum(1 for row in rows if row[0] >= threshold and row[1]) /
                                   sum(1 for row in rows if row[0] >= threshold), 6)
                             if any(row[0] >= threshold for row in rows) else None)
            } for threshold in (0.5, 0.6, 0.7, 0.8, 0.9)
        }
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    fit_parser = sub.add_parser("fit", help="Fit temperature on a validation dataset only.")
    fit_parser.add_argument("validation", type=Path)
    fit_parser.add_argument("--output", type=Path, required=True)
    eval_parser = sub.add_parser("evaluate", help="Evaluate frozen temperature on held-out test data.")
    eval_parser.add_argument("test", type=Path)
    eval_parser.add_argument("--temperature", type=Path, required=True)
    eval_parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        cases = load(args.validation if args.command == "fit" else args.test)
        if args.command == "fit":
            temperature = fit_temperature(cases)
            result = {"method": "temperature_scaling", "fit_split": "validation",
                      "temperature": round(temperature, 8),
                      "validation_before": metrics(cases, 1.0),
                      "validation_after": metrics(cases, temperature),
                      "warning": "Do not report validation metrics as held-out test performance."}
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        else:
            calibration = json.loads(args.temperature.read_text(encoding="utf-8"))
            temperature = calibration.get("temperature")
            if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or temperature <= 0:
                raise ValueError("Temperature file must contain a positive numeric temperature.")
            result = {"method": "frozen_temperature_scaling", "temperature": temperature,
                      "test_before": metrics(cases, 1.0), "test_after": metrics(cases, temperature),
                      "warning": "Use this held-out test once after freezing the calibration procedure."}
            rendered = json.dumps(result, indent=2)
            if args.output:
                args.output.write_text(rendered + "\n", encoding="utf-8")
            print(rendered)
    except (ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
