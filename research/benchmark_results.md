# Benchmark and validation results

**Public benchmark scoring harness: IMPLEMENTED; benchmark runs: NOT RUN.** The repository now includes an offline scorer for official FEVER, RAGTruth and HaluEval files plus a documented prediction contract and fair-comparison protocol. No ProofLoop predictions have yet been generated and scored on these datasets. No public benchmark score, held-out ProofLoop evaluation, baseline comparison or ablation result is claimed. No model API credentials were configured during repository CI.

## Automated software validation

GitHub Actions runs are the source of truth for test/build status. The current workflow covers backend API tests and a frontend production build. These tests validate software behaviour; they are not factuality benchmark scores.

| Validation | Status | Sample size / scope | Interpretation |
|---|---|---:|---|
| Backend API tests | Run in CI | See linked workflow logs | Software regression checks only |
| Frontend production build | Run in CI | Full Next.js build | Compilation/build check only |
| Provider-backed question generation | NOT RUN live | 0 live provider calls | Requires user API credentials |
| Target-model experiments | NOT RUN | 0 | Requires configured target model |
| Claim verification quality | NOT RUN | 0 human-labelled claims | Requires annotated evidence/claims |
| Retrieval Recall@k / MRR / nDCG | NOT RUN | 0 judged queries | Requires relevance labels |
| Baseline comparison | NOT RUN | 0 | No fair comparison data |
| Ablation study | NOT RUN | 0 | No controlled experiments |
| Language-wise evaluation | NOT RUN | 0 | No human-reviewed language test set |

## Implemented descriptive metrics

The API endpoint `GET /api/v1/experiments/{experiment_id}/evaluation` calculates precision, recall, F1 and accuracy over human-adjudicated claims only:
- CONFIRMED is treated as a positive human label.
- OVERTURNED is treated as a negative human label.
- Machine CONTRADICTED is the predicted positive class.
- UNCLEAR and INSUFFICIENT_EVIDENCE human decisions are excluded.

This is an in-sample descriptive measure. It is not a held-out benchmark, a statistical significance claim or evidence of generalisation.

## Public benchmark implementation status

| Item | Status | Notes |
|---|---|---|
| FEVER scorer | Implemented, not run | Verdict metrics, complete evidence-set accuracy and FEVER score; shared_task_dev (19,998 claims) is the primary labelled development split |
| RAGTruth scorer | Implemented, not run | Character-span and response-level metrics; official train/test filtering supported |
| HaluEval scorer | Implemented, not run | Paired correct/hallucinated answer decisions for QA, dialogue and summarization |
| Official dataset downloader | Implemented, not run | Fetches FEVER shared_task_dev and paper_dev, optional FEVER Wikipedia corpus, RAGTruth response/source files and HaluEval QA; records SHA-256 manifest |\n| FEVEROUS | Not implemented | Table-cell evidence adapter remains future work |
| ProofLoop prediction export | Not yet connected | Current scorer consumes stable-ID JSONL predictions; live pipeline export and benchmark inference still need implementation/execution |
| Public benchmark results | NOT RUN | No scores should be displayed as measured results |

Protocol: [public benchmark protocol](public_benchmark_protocol.md). Downloaded benchmark data and predictions are excluded from Git.

## Required next experiments

1. Build a versioned, human-reviewed evaluation set with claim-level labels and evidence IDs.
2. Create source/question-family-level train/dev/test splits to reduce leakage.
3. Measure BM25 retrieval against human-judged relevance.
4. Compare lexical BM25, dense multilingual retrieval, hybrid retrieval and reranking on the same examples.
5. Compare direct LLM judgement with evidence-conditioned judgement.
6. Report per-language and per-script results only where sample size and reviewer competence support them.
7. Run ablations and bootstrap confidence intervals.
8. Attach experiment IDs, sample sizes, denominators, model versions, prompts, latency and cost to every reported result.

Do not populate numerical benchmark results until actual experiment artifacts exist.
