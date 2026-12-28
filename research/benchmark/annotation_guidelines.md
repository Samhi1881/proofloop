# Human annotation guidelines

## Purpose
Create a reliable, auditable reference set for factual-claim verification across Indian English and regional-language code-mixing. Language coverage is determined by actual data and qualified reviewers; do not assume one language represents all Indian code-mixing.

## Unit of annotation
Annotate one independently verifiable factual proposition at a time. Preserve the original wording, spelling, script, code-switching and transliteration. Split compound statements into atomic claims while retaining links to the original response.

## Verdict labels
- **SUPPORTED:** cited evidence directly supports the proposition in its relevant time and geographic context.
- **CONTRADICTED:** reliable evidence directly conflicts with the proposition.
- **INSUFFICIENT_EVIDENCE:** available evidence does not establish either support or contradiction.
- **CONFLICTING_EVIDENCE:** credible sources materially disagree or evidence supports incompatible conclusions.

Do not treat absence of a search result as contradiction. Distinguish outdated facts, opinions, predictions and unverifiable claims. Record dates and scope where they affect truth.

## Evidence requirements
Attach source identifiers and exact supporting/contradicting quotations. Prefer primary sources, official datasets, peer-reviewed research and reputable reporting. Record publication/update dates. A URL alone is not evidence: capture the passage and enough context to interpret it.

## Language and fairness
Annotators should be competent in the language combination they label. Record language_pair and observed script(s), including mixed-script and Romanized forms. Use `unknown` rather than guessing. Do not silently translate away ambiguity, honorifics, negation, modality, quantities or named entities. Keep a normalized_text only as an additional field.

## Process
1. Two independent annotators label each claim and evidence.
2. Compare labels and identify disagreement.
3. A qualified adjudicator resolves disagreement with a written rationale.
4. Preserve original labels and adjudication note.
5. Exclude unresolved claims from the primary metric; report their count separately.

## Quality controls
- Blind annotators to model predictions.
- Use source-disjoint train/dev/test partitions; prevent near-duplicate claims and syndicated copies crossing splits.
- Report agreement (Cohen's kappa for two annotators where assumptions fit; otherwise a suitable multi-rater statistic), raw agreement and adjudication rate.
- Audit a sample of evidence quotations and source dates.
- Report performance by language pair, script, transliteration, domain and verdict only where sample sizes support interpretation.
- Publish counts and confidence intervals. Suppress or aggregate tiny groups to protect privacy and avoid unstable claims.

## Consent and privacy
Do not collect private conversations, personal identifiers or sensitive attributes without a lawful basis and explicit consent. Redact personal data. Store annotator identifiers separately from released data. Document licences, consent, retention and access controls.
