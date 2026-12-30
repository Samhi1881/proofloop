# Baseline and ablation reporting template

**Status: TEMPLATE ONLY — no comparison results are claimed.**

## Experiment identity

| Field | Value |
|---|---|
| Run ID | [unique ID] |
| Dataset / version | [name and release] |
| Split | [train/dev/test] |
| Scored N | [count] |
| Dataset SHA-256 | [hash] |
| Prediction artifact | [path] |
| Code commit | [SHA] |
| Date | [UTC timestamp] |

## Systems compared

| System | Retrieval | Reranker | Verifier | Human review | Status |
|---|---|---|---|---|---|
| B0 | BM25 | None | Fixed/shared verdict policy | No | NOT RUN |
| B1 | Dense | None | Same policy | No | NOT RUN |
| B2 | BM25 + dense RRF | None | Same policy | No | NOT RUN |
| B3 | BM25 + dense RRF | Cross-encoder | Same policy | No | NOT RUN |
| B4 | Same evidence context | None | Target model only | No | NOT RUN |
| P1 | Full selected retrieval | Selected reranker | Independent verifier | Human adjudication | NOT RUN |

Keep model versions, prompt budgets, evidence corpus, sample IDs and thresholds fixed wherever possible. Where this is impossible, document the difference. A target-only vs independent-verifier comparison is an ablation only when all other conditions are controlled.

## Required metrics

| Metric | B0 | B1 | B2 | B3 | B4 | P1 |
|---|---:|---:|---:|---:|---:|---:|
| Accuracy | — | — | — | — | — | — |
| Macro-F1 | — | — | — | — | — | — |
| Precision | — | — | — | — | — | — |
| Recall | — | — | — | — | — | — |
| Evidence Recall@5 | — | — | — | — | — | — |
| MRR | — | — | — | — | — | — |
| nDCG@5 | — | — | — | — | — | — |
| Median latency (ms) | — | — | — | — | — | — |
| p95 latency (ms) | — | — | — | — | — | — |
| Tokens / example | — | — | — | — | — | — |
| Cost / example | — | — | — | — | — | — |
| Prediction coverage | — | — | — | — | — | — |

Use task-appropriate metrics. Do not fill a cell if the metric does not apply; explain why. Include confusion matrices and per-class metrics in the result artifact.

## Ablation register

| ID | Change | Hypothesis | Required controls | Status |
|---|---|---|---|---|
| A1 | Remove dense retrieval | Quantify dense retrieval contribution | Same queries/corpus/verifier | NOT RUN |
| A2 | Remove reranker | Quantify reranking contribution | Same candidate pool | NOT RUN |
| A3 | Remove independent verifier | Quantify independent verification contribution | Same target outputs/evidence | NOT RUN |
| A4 | Remove evidence context | Quantify evidence conditioning | Same claim set/verifier | NOT RUN |
| A5 | Disable atomic claim extraction | Compare response-level and claim-level decisions | Same responses/review protocol | NOT RUN |
| A6 | Remove human adjudication | Quantify effect on confirmed failure precision and reviewer workload | Same candidate cases | NOT RUN |

## Statistical reporting

- Report exact sample sizes, class distributions, missing IDs and exclusions.
- Use paired bootstrap confidence intervals on the same examples for system comparisons.
- Resample by source/question group where examples are clustered.
- Report variability across seeds where stochastic inference is used.
- Do not claim statistical significance from overlapping or tiny groups without a justified test.
- Report negative findings and operational failures.
- Never combine FEVER, RAGTruth and HaluEval scores into one headline accuracy.

## Interpretation

Write the interpretation only after results exist. Separate measured results, hypotheses, and limitations. Do not infer causal component contribution from different datasets, different sample sizes or uncontrolled prompts.
