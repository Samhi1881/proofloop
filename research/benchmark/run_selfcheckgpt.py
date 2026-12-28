"""Run the official SelfCheckGPT scoring implementation on prepared JSONL.

Input row fields:
  example_id: stable ID
  response: original generated passage
  sentences: sentence strings aligned to human labels
  sampled_passages: independently sampled responses to the same prompt
  language_pair: optional metadata

The official package's NLI, BERTScore and n-gram variants are supported.
The default is NLI. Scores are anomaly scores: higher means more likely
non-factual. Thresholding is deliberately left to validation-set calibration.
"""
import argparse
import json
from pathlib import Path


def buildScorer(method, device):
    try:
        from selfcheckgpt.modeling_selfcheck import SelfCheckBERTScore, SelfCheckNLI, SelfCheckNgram
    except ImportError as error:
        raise SystemExit("Install optional dependencies: pip install -r requirements-selfcheck.txt") from error
    if method == "nli":
        return SelfCheckNLI(device=device)
    if method == "bertscore":
        return SelfCheckBERTScore(rescale_with_baseline=True)
    if method == "ngram":
        return SelfCheckNgram(n=1)
    raise ValueError("method must be nli, bertscore or ngram")


def scoreRows(rows, method="nli", device="cpu"):
    scorer = buildScorer(method, device)
    output = []
    for row in rows:
        if not row.get("example_id") or not row.get("response"):
            raise ValueError("Every row requires example_id and response.")
        sentences = row.get("sentences") or []
        samples = row.get("sampled_passages") or []
        if not sentences or len(samples) < 2:
            raise ValueError("Each row requires sentence-split response and at least two sampled_passages.")
        scores = scorer.predict(sentences=sentences, sampled_passages=samples)
        if method == "ngram":
            scores = scores["sent_level"]["avg_neg_logprob"]
        if len(scores) != len(sentences):
            raise ValueError("SelfCheckGPT returned a score count that does not match the sentence count.")
        for sentenceIndex, (sentence, score) in enumerate(zip(sentences, scores)):
            output.append({
                "example_id": row["example_id"],
                "sentence_index": sentenceIndex,
                "sentence": sentence,
                "language_pair": row.get("language_pair", "unspecified"),
                "method": "selfcheckgpt_" + method,
                "score_direction": "higher_is_more_likely_hallucinated",
                "score": float(score)
            })
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--method", choices=["nli", "bertscore", "ngram"], default="nli")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    results = scoreRows(rows, args.method, args.device)
    Path(args.output).write_text("".join(json.dumps(row, ensure_ascii=False) + chr(10) for row in results), encoding="utf-8")
    print(json.dumps({"method": "selfcheckgpt_" + args.method, "scored_examples": len(results), "output": args.output}, indent=2))


if __name__ == "__main__":
    main()
