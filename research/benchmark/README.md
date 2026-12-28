# ProofLoop benchmark package

This directory defines the dataset contract and reproducible evaluation protocol. It contains no fabricated examples or performance claims.

## Files
- `claim_schema.json`: JSON Schema for one annotated claim.
- `annotation_guidelines.md`: annotator instructions and adjudication.
- `evaluate.py`: standard-library evaluator for adjudicated JSONL labels.
- `sample_unlabelled.jsonl`: one explicitly synthetic format example; excluded from evaluation.

## Dataset policy
Use only licensed/public-domain or explicitly consented material. Preserve original text and script. Do not infer a language from names or geography. Record annotator confidence and uncertainty. Keep train/dev/test partitions source-disjoint and, where feasible, topic-disjoint. Never use the test set for prompt tuning or threshold selection.

## Run
```bash
python evaluate.py --input adjudicated_test.jsonl --output metrics.json
```

Input is one JSON object per line with `gold_verdict` and `predicted_verdict` from: `SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `CONFLICTING_EVIDENCE`. Optional fields: `language_pair`, `script`, `source_id`, `retrieved_source_ids`, `relevant_source_ids`, `annotator_agreement`.

Only adjudicated labels should be scored. The evaluator excludes rows with `adjudicated` explicitly set to false and reports the scored row count.
