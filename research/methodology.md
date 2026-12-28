# Methodology and evaluation protocol

## Research question
Does uncertainty-aware, cross-lingual evidence retrieval and atomic claim verification improve the detection and correction of factual failures in GenAI responses to Indian English–regional-language code-mixed prompts?

## Experimental unit
A target-model response to one approved question under a recorded provider/model/configuration. Claim-level verification is a nested unit; do not treat claims from one response as independent responses in statistical tests.

## Pipeline protocol
1. Freeze question set and source corpus version.
2. Record provider, model identifier, model parameters, timestamp and target response.
3. Extract atomic factual claims while retaining original spans and language metadata.
4. Retrieve document passages and persist exact text, source metadata and ranking scores.
5. Assess each claim against only retrieved evidence.
6. Obtain human labels with reviewer instructions and adjudication for disagreement.
7. Correct only confirmed contradicted claims, citing evidence identifiers.
8. Independently retest corrections; preserve original and retest records.

## Label policy
Machine verdicts: SUPPORTED, CONTRADICTED, INSUFFICIENT_EVIDENCE, CONFLICTING_EVIDENCE.
Human review decisions: CONFIRMED, OVERTURNED, UNCLEAR, INSUFFICIENT_EVIDENCE.
Do not collapse insufficient evidence into contradiction. Record reviewer language competence and adjudication provenance.

## Dataset design
Use source-level or question-family-level splits to reduce leakage. Maintain separate development, validation and held-out test sets. Record dataset version, licence, publisher, language/script profile, sample IDs and transformation history. Preserve original code-mixed input. Translations and transliterations are auxiliary views, never replacements for source text.

## Metrics
Report retrieval metrics (Recall@k, MRR@k, nDCG@k) only with human relevance labels. Report claim classification precision, recall, macro-F1, confusion matrix and class denominators. Report coverage/abstention and calibration only when confidence semantics and labels support those analyses. End-to-end correction success requires an independently supported retest.

## Statistical analysis
Use paired comparisons on the same examples. Bootstrap at question-family or source level, not at individual claim level when claims are clustered. Report confidence intervals, sample sizes, denominators and multiple-comparison handling. Use inter-annotator agreement where multiple annotators label the same items.

## Current status
This file specifies the protocol. No human-labelled benchmark, held-out test split, baseline comparison or ablation has been run yet. The current API's human-adjudicated metrics are descriptive and in-sample.
