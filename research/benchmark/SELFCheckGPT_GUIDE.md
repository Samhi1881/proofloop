# SelfCheckGPT reproduction

This adapter calls the official `selfcheckgpt` package and preserves its anomaly scores. It does not replace SelfCheckGPT with a generic LLM prompt.

## Install

Use an isolated Python environment:

```bash
pip install -r requirements-selfcheck.txt
```

The official NLI variant uses a pretrained DeBERTa-v3-large Multi-NLI model and may download model weights on first use. Use a GPU where available; CPU inference can be slow. The package also provides BERTScore and n-gram variants.

## Prepare input

One JSON object per line:

```json
{"example_id":"ex-001","language_pair":"en-hi","response":"The generated response. It contains two factual sentences.","sentences":["The generated response.","It contains two factual sentences."],"sampled_passages":["Alternative sampled response one.","Alternative sampled response two.","Alternative sampled response three."]}
```

The sampled passages must be independently generated from the same prompt/model setup, using documented sampling parameters. Do not use unrelated text as samples.

## Run

```bash
python run_selfcheckgpt.py --input selfcheck_input.jsonl --output selfcheck_scores.jsonl --method nli --device cpu
```

The output is one JSONL row per sentence, with `example_id`, `sentence_index`, `sentence`, and anomaly `score`; higher means more likely non-factual. Join these rows to independently adjudicated binary sentence labels by `(example_id, sentence_index)` to create `gold_hallucinated`. Evaluate scores using:

```bash
python evaluate_binary_scores.py --input selfcheck_gold_scores.jsonl --output selfcheck_metrics.json --threshold 0.5
```

The threshold must be selected on a validation split, never tuned on the held-out test set. The binary scorer expects one record per sentence with `gold_hallucinated` and `score`. Report AUROC and average precision as the primary threshold-independent metrics; report thresholded precision/recall/F1 only with a validation-selected threshold.

## Scope and caveats

- SelfCheckGPT is a reference-free consistency detector, not an evidence-grounded four-way claim verifier. Do not force its raw scores into ProofLoop's four verdict classes.
- Sentence segmentation must be consistent with the annotation unit. Preserve original code-mixed text; do not translate before scoring unless translation is a separately declared experimental condition.
- The published method is based on independently sampled responses. Record model ID, temperature, top-p, sample count, seed where supported, and generation cost.
- Report language-pair results only where sample counts are adequate. The original NLI checkpoint is not automatically validated for Indian code-mixed languages.
- Cite Manakul et al., EMNLP 2023, and the official implementation: https://github.com/potsawee/selfcheckgpt
