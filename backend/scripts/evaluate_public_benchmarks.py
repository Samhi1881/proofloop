"""Score ProofLoop predictions against official public hallucination benchmarks.

This evaluator never calls a model. It scores saved predictions against the
benchmark's official labels and emits reproducible JSON with dataset/split
metadata. Keep downloaded benchmark data outside Git.
"""
import argparse
import json
from pathlib import Path


def read_jsonl(path):
    rows = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as error:
                    raise ValueError(f"{path}:{line_number}: {error}") from error
    return rows


def read_json(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def safe_div(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def classification_metrics(gold, predicted, labels):
    if len(gold) != len(predicted):
        raise ValueError("Gold and prediction arrays must have identical lengths.")
    matrix = {label: {other: 0 for other in labels} for label in labels}
    for actual, guess in zip(gold, predicted):
        if actual not in matrix or guess not in matrix:
            raise ValueError(f"Unexpected label: gold={actual!r}, prediction={guess!r}")
        matrix[actual][guess] += 1
    per_class = {}
    f1_values = []
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in labels if other != label)
        fn = sum(matrix[label][other] for other in labels if other != label)
        precision = safe_div(tp, tp + fp)
        recall = safe_div(tp, tp + fn)
        f1 = safe_div(2 * precision * recall, precision + recall)
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1,
                            "support": sum(matrix[label].values())}
        f1_values.append(f1)
    count = len(gold)
    accuracy = safe_div(sum(g == p for g, p in zip(gold, predicted)), count)
    return {"sample_size": count, "accuracy": accuracy,
            "macro_f1": safe_div(sum(f1_values), len(f1_values)),
            "per_class": per_class, "confusion_matrix": matrix}


def load_predictions(path):
    rows = read_jsonl(path)
    result = {}
    for row in rows:
        key = str(row.get("id", ""))
        if not key:
            raise ValueError("Every prediction row must contain an id.")
        if key in result:
            raise ValueError(f"Duplicate prediction id: {key}")
        result[key] = row
    return result


def score_fever(gold_path, prediction_path):
    gold_rows = read_jsonl(gold_path)
    predictions = load_predictions(prediction_path)
    gold_labels, predicted_labels = [], []
    evidence_correct = 0
    evidence_eligible = 0
    fever_score = 0
    missing = []
    for row in gold_rows:
        key = str(row["id"])
        prediction = predictions.get(key)
        if prediction is None:
            missing.append(key)
            continue
        actual = str(row["label"]).upper().replace(" ", "_")
        guess = str(prediction.get("predicted_label", "")).upper().replace(" ", "_")
        if actual == "NOT_ENOUGH_INFO":
            actual = "NOTENOUGHINFO"
        if guess == "NOT_ENOUGH_INFO":
            guess = "NOTENOUGHINFO"
        gold_labels.append(actual)
        predicted_labels.append(guess)
        evidence_sets = row.get("evidence") or []
        predicted_evidence = {
            (str(item[0]), int(item[1])) if isinstance(item, (list, tuple)) and len(item) >= 2
            else (str(item.get("page", "")), int(item.get("sentence_id", -1)))
            for item in prediction.get("predicted_evidence", [])
        }
        evidence_ok = False
        if actual != "NOTENOUGHINFO" and actual != "NOT_ENOUGH_INFO":
            evidence_eligible += 1
            for evidence_set in evidence_sets:
                required = set()
                for evidence in evidence_set:
                    if isinstance(evidence, (list, tuple)) and len(evidence) >= 4:
                        page, sentence_id = evidence[2], evidence[3]
                        if page is not None and sentence_id is not None:
                            required.add((str(page), int(sentence_id)))
                if required and required.issubset(predicted_evidence):
                    evidence_ok = True
                    break
        if evidence_ok:
            evidence_correct += 1
        label_ok = guess == actual or (guess == "NOT_ENOUGH_INFO" and actual == "NOTENOUGHINFO") or (guess == "NOTENOUGHINFO" and actual == "NOT_ENOUGH_INFO")
        if label_ok and (actual in {"NOTENOUGHINFO", "NOT_ENOUGH_INFO"} or evidence_ok):
            fever_score += 1
    metrics = classification_metrics(gold_labels, predicted_labels,
                                     ["SUPPORTS", "REFUTES", "NOTENOUGHINFO"])
    return {"benchmark": "FEVER", "task": "claim_verdict_and_evidence",
            "gold_rows": len(gold_rows), "scored_rows": len(gold_labels),
            "missing_prediction_ids": missing, "verdict_metrics": metrics,
            "evidence_complete_accuracy": safe_div(evidence_correct, evidence_eligible),
            "evidence_eligible": evidence_eligible,
            "fever_score": safe_div(fever_score, len(gold_labels)),
            "fever_score_definition": "correct verdict and at least one complete gold evidence set; NEI requires correct verdict"}


def span_token_set(spans):
    tokens = set()
    for span in spans:
        start, end = int(span["start"]), int(span["end"])
        if start < 0 or end <= start:
            continue
        tokens.update(range(start, end))
    return tokens


def score_ragtruth(gold_path, prediction_path, split="all"):
    gold_rows = read_jsonl(gold_path)
    if split != "all":
        gold_rows = [row for row in gold_rows if str(row.get("split", "")).casefold() == split.casefold()]
        if not gold_rows:
            raise ValueError(f"No RAGTruth rows found for split={split!r}. Check the official file and split name.")
    predictions = load_predictions(prediction_path)
    tp = fp = fn = 0
    case_gold, case_pred = [], []
    missing = []
    for row in gold_rows:
        key = str(row["id"])
        prediction = predictions.get(key)
        if prediction is None:
            missing.append(key)
            continue
        gold_spans = [item for item in (row.get("labels") or [])
                      if isinstance(item, dict) and "start" in item and "end" in item
                      and not item.get("implicit_true", False)]
        predicted_spans = prediction.get("predicted_spans") or []
        gold_chars = span_token_set(gold_spans)
        predicted_chars = span_token_set(predicted_spans)
        tp += len(gold_chars & predicted_chars)
        fp += len(predicted_chars - gold_chars)
        fn += len(gold_chars - predicted_chars)
        case_gold.append("HALLUCINATION" if gold_chars else "NO_HALLUCINATION")
        case_pred.append("HALLUCINATION" if predicted_chars else "NO_HALLUCINATION")
    precision = safe_div(tp, tp + fp)
    recall = safe_div(tp, tp + fn)
    span_f1 = safe_div(2 * precision * recall, precision + recall)
    return {"benchmark": "RAGTruth", "task": "character_span_hallucination_detection",
            "gold_rows": len(gold_rows), "scored_rows": len(case_gold),
            "missing_prediction_ids": missing,
            "span_metrics": {"character_precision": precision, "character_recall": recall,
                             "character_f1": span_f1, "tp_characters": tp,
                             "fp_characters": fp, "fn_characters": fn},
            "case_metrics": classification_metrics(case_gold, case_pred,
                ["HALLUCINATION", "NO_HALLUCINATION"])}


def score_halueval(gold_path, prediction_path, task):
    gold_payload = read_json(gold_path)
    if not isinstance(gold_payload, list):
        raise ValueError("HaluEval task JSON must contain a list of examples.")
    predictions = load_predictions(prediction_path)
    gold_labels, predicted_labels, missing = [], [], []
    for index, row in enumerate(gold_payload):
        key = str(row.get("id", index))
        prediction = predictions.get(key)
        if prediction is None:
            missing.append(key)
            continue
        # The published task-specific files pair a reference answer with a
        # generated hallucinated answer. Score the two judgements separately.
        answer_fields = {"qa": ("right_answer", "hallucinated_answer"),
                         "dialogue": ("right_response", "hallucinated_response"),
                         "summarization": ("right_summary", "hallucinated_summary")}
        fields = answer_fields.get(task)
        if not fields:
            raise ValueError("HaluEval --task must be qa, dialogue or summarization.")
        for field, expected in ((fields[0], "NO"), (fields[1], "YES")):
            if field not in row:
                continue
            actual_prediction = str(prediction.get(field + "_hallucination", "")).upper()
            gold_labels.append(expected)
            predicted_labels.append(actual_prediction)
    return {"benchmark": "HaluEval", "task": task + "_paired_answer_detection",
            "gold_rows": len(gold_payload), "scored_decisions": len(gold_labels),
            "missing_prediction_ids": missing,
            "metrics": classification_metrics(gold_labels, predicted_labels, ["YES", "NO"]),
            "note": "Paired right/hallucinated answers are scored as separate decisions."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", choices=["fever", "ragtruth", "halueval"], required=True)
    parser.add_argument("--gold", type=Path, required=True, help="Official benchmark split file")
    parser.add_argument("--predictions", type=Path, required=True, help="ProofLoop predictions in JSONL")
    parser.add_argument("--task", default="qa", help="HaluEval task: qa, dialogue or summarization")
    parser.add_argument("--split", default="test", help="Official split name; RAGTruth supports train/test/all")
    parser.add_argument("--model", default="unspecified", help="Model/system identifier")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.benchmark == "fever":
        result = score_fever(args.gold, args.predictions)
    elif args.benchmark == "ragtruth":
        result = score_ragtruth(args.gold, args.predictions, args.split)
    else:
        result = score_halueval(args.gold, args.predictions, args.task)
    result["split"] = args.split
    result["system"] = args.model
    result["prediction_file"] = args.predictions.name
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
