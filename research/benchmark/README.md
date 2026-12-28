# ProofLoop benchmark package

This package defines the dataset contract and reproducible evaluation tools. It contains no fabricated performance claims.

## Files

- `claim_schema.json`: schema for one annotated claim.
- `annotation_guidelines.md`: annotator instructions and adjudication.
- `evaluate.py`: claim-level metrics for one system.
- `comparison_schema.json`: shared paired comparison record.
- `compare_systems.py`: paired multi-system metrics, language breakdowns and bootstrap accuracy differences.
- `baseline_reproduction_matrix.md`: method requirements and honest reproduction status.
- `run_selfcheckgpt.py`: optional adapter for the official SelfCheckGPT package (NLI, BERTScore or n-gram).
- `evaluate_binary_scores.py`: AUROC, average precision and validation-threshold binary metrics.
- `SELFCheckGPT_GUIDE.md`: setup, input format and reproduction caveats.
- `sample_unlabelled.jsonl`: synthetic format example; excluded from evaluation.

## External comparison targets

The planned external comparison includes SelfCheckGPT, FActScore, SAFE, ARES and RAGAS. SelfCheckGPT now has an optional adapter using its official package and a separate binary anomaly-score evaluator. Its scores are not four-way evidence verdicts. These methods address different tasks. The reproduction matrix documents the inputs and implementation requirements. They are **not yet integrated or benchmarked**; do not describe them as completed reproductions.

## Paired comparison input

One JSON object per line. Every adjudicated row must include an `example_id`, `gold_verdict`, and predictions from every system being compared. Prediction keys should use stable IDs such as `selfcheckgpt`, `factscore`, `safe`, `ares`, `ragas`, and `proofloop`. Optional latency/cost and retrieved passage IDs are supported. See `comparison_schema.json`.

Run:

```bash
python compare_systems.py --input paired_predictions.jsonl --output comparison.json
```

The evaluator uses the intersection of systems present on every scored row, excludes explicitly unadjudicated rows, reports per-language accuracy, retrieval Recall@5/MRR/nDCG@5 where relevance labels are supplied, and paired bootstrap confidence intervals for ProofLoop's accuracy difference against each baseline.

## Fairness and limitations

- Shared test examples and gold labels are mandatory for direct comparisons.
- A method-specific score is not interchangeable with claim-verdict accuracy.
- RAGAS and ARES are RAG evaluation frameworks; SelfCheckGPT, FActScore and SAFE have different factuality-evaluation designs.
- A faithful reproduction requires the published method's essential procedure, not merely a similarly named prompt.
- Missing values are reported as null, not zero.
- No benchmark result is claimed until dataset, configuration, predictions and output artifacts are committed.
- Preserve source licenses, consent, language/script metadata and source-disjoint test splits.
