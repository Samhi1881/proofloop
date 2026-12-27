# ProofLoop experiment protocol

**Protocol status:** Initial design; not yet an executed study.  
**Research cutoff:** 27 December 2026.

## Research question

Does uncertainty-guided, cross-lingual, evidence-grounded verification improve detection and correction of factual failures in multilingual and code-mixed model responses, while maintaining useful precision, coverage, latency and cost?

## Unit of analysis

The primary unit is an atomic factual claim extracted from a model response. Response-level outcomes are derived from claim-level annotations using a documented aggregation rule. Question, response, claim, evidence passage, reviewer decision and correction must retain stable identifiers.

## Pilot workflow

1. Register model/provider, model version, language profile, prompt version, decoding parameters, retrieval configuration and random seed.
2. Generate five candidate adversarial questions.
3. Obtain human approval and linguistic review before model execution.
4. Run the target model; default to three repetitions when budget allows.
5. Preserve exact prompts and outputs, timestamps, latency, token usage and provider errors.
6. Extract atomic claims while preserving original text and language/script metadata.
7. Retrieve independent evidence and retain source URL, title, publication/access date and passage.
8. Classify each claim as SUPPORTED, CONTRADICTED, INSUFFICIENT EVIDENCE or CONFLICTING EVIDENCE.
9. Collect human labels CONFIRMED, LIKELY or UNCLEAR separately from machine predictions.
10. Produce evidence-grounded correction only when evidence is adequate; otherwise abstain.
11. Re-verify the correction with an independent verification path and evaluate unseen questions.

## Annotation protocol

- Reviewers must be competent in the language combination being assessed.
- Keep original text visible; translations/transliterations are optional aids, not replacements.
- Preserve negation, entities, numbers, dates, locations, relations and intent.
- Record linguistic naturalness separately from factual correctness.
- Use two independent reviewers where feasible and a third adjudicator for disagreement.
- Report agreement and unresolved ambiguity. Do not call model-generated labels human gold.

## Baselines and controls

Compare BM25, multilingual dense retrieval, hybrid RRF, hybrid plus reranking, direct LLM judgement and evidence-conditioned judgement. Use the same response set, evidence corpus, prompts, labels and test split for paired comparisons. Label adaptations honestly; do not imply faithful reproduction without matching the original method.

## Metrics

Report precision, recall, macro-F1, confusion matrix, AUROC/AUPRC where appropriate, calibration, abstention, coverage, retrieval Recall@k/MRR/nDCG, latency, cost and reviewer workload. Always display numerator, denominator and sample size. Use bootstrap confidence intervals and paired statistical tests where assumptions are met.

## Leakage and reproducibility controls

Split by source or question family when possible. Keep test labels locked during tuning. Record dataset versions, code commit, environment, model identifiers, prompts, parameters and retrieval configuration. A stored replay is not a live provider rerun.

## Current execution status

No benchmark or model experiment is claimed by this protocol file. Results remain NOT RUN until persisted experiment artifacts are available.
