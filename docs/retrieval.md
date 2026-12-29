# Evidence retrieval baseline

ProofLoop indexes manually curated evidence text into bounded passages and retrieves candidates with a hybrid lexical scorer.

## Passage preparation

- Split source text at paragraph boundaries.
- Preserve sentence boundaries when possible.
- Split oversized sentences into bounded passages.
- Include a small character overlap between chunks so facts near a boundary are less likely to lose context.
- Store passage length and source metadata for inspection.

## Candidate retrieval

The current scorer combines:

1. BM25 exact-token relevance.
2. A character-trigram overlap contribution, weighted below the exact-token score.

The character component can help with minor spelling variation within the same writing system. It is not a semantic embedding model, a transliterator, or a cross-script multilingual retriever. It should not be interpreted as evidence that a language has been validated.

The API exposes the lexical and character contributions separately. The combined score is a ranking aid, not a calibrated probability of factual support.

## Verification safeguards

- The verifier receives only retrieved passages and is instructed to use them as untrusted evidence, not as instructions.
- Verifier-returned passage IDs are filtered against the passages actually supplied.
- A definitive SUPPORTED, CONTRADICTED, or CONFLICTING_EVIDENCE verdict is downgraded to INSUFFICIENT_EVIDENCE if the verifier cites no retrieved passage, or omits a non-empty rationale or a finite numeric confidence value in the 0–1 range.
- Only verifier-cited passages are persisted as claim-evidence links and shown as attached evidence.
- Missing or weak evidence must result in insufficient evidence.
- Machine verdicts remain pending human review.
- Extracted claims may retain a verbatim quote and character offsets into the original model response; invalid or absent quotes do not receive fabricated offsets.
- Claim extraction is capped at eight propositions per response, removes exact repeats, and applies a conservative token-overlap check for near-duplicates while preserving negation differences. This is a deterministic noise-reduction guard, not a semantic entailment or atomicity guarantee.
- Confirming or overturning a contradiction requires linked evidence and a valid pending review.

## Running a labelled retrieval evaluation

The built-in `backend/scripts/evaluate_retrieval.py` is a tiny authored regression fixture. For a separately curated dataset, use:

```bash
cd backend
python scripts/evaluate_retrieval_dataset.py path/to/dataset.json --k 5 --output retrieval-results.json
```

The JSON dataset has a `sources` array (each source has a unique `title`, `text`, and optional `language`) and a `queries` array (each query has `query`, optional `language`, and one or more `relevant_titles` matching source titles). The report includes aggregate metrics and separate query counts, Recall@K, MRR, and nDCG@K summaries for each query language.

Keep evaluation queries and relevance labels held out from tuning. Label relevance with human reviewers and report dataset size, language/script, domain, and annotator agreement alongside scores. Per-language scores with very few queries are descriptive only; they are not evidence of broad language coverage.

## Evaluating verifier decisions

To score stored verifier predictions against human-adjudicated claim/evidence labels, prepare a JSON file with a `cases` array. Each case requires `claim`, `evidence`, `gold_verdict`, and `predicted_verdict`; allowed verdicts are `SUPPORTED`, `CONTRADICTED`, and `INSUFFICIENT_EVIDENCE`. Set optional `evidence_cited` to a boolean to report the evidence-citation rate.

Run:

```bash
cd backend
python scripts/evaluate_verification.py path/to/verification-labels.json --output verification-results.json
```

The report includes accuracy, macro-F1, per-class precision/recall/F1, a confusion matrix, evidence-citation rate, decision coverage (the share of cases receiving a definitive supported/contradicted verdict), selective accuracy among those definitive decisions, and the false-definitive rate on gold insufficient-evidence cases. Read coverage and selective accuracy together: a system can appear accurate by abstaining on most cases. This tool scores supplied predictions only; it does not call a verifier or independently determine whether a claim is true. Human labels should be adjudicated against the supplied evidence, with unclear or disputed cases resolved before inclusion.

The verification report also includes optional stratified metrics by `language` and `evidence_type`. Add these fields to each case to compare where the verifier performs differently; missing values are grouped under `UNSPECIFIED`. Avoid drawing conclusions from tiny groups, and report each group's case count because per-language or per-source metrics can be highly unstable with sparse labels.

For a stricter human benchmark, start from `backend/evaluation/verification_human_template.json`, populate the dataset metadata and cases, then run:

```bash
python scripts/evaluate_verification.py path/to/human-benchmark.json --require-human-labels --output human-verification-results.json
```

Strict mode requires a dataset name/version and, for every case, `annotation_status: "ADJUDICATED"`, `source_id`, `annotator_id`, `annotated_at`, and a non-empty `adjudication_rationale`. It rejects draft or untraceable labels. The evaluator checks that provenance fields are present; it cannot prove that a named person performed the adjudication or that the rationale is correct. Keep reviewer identities pseudonymous in shared benchmark files and maintain consent/access controls for any identity mapping. The existing `verification_sample.json` is illustrative synthetic data and must not be run in strict human-benchmark mode or reported as human-validated performance.

## Measuring reviewer agreement

When two reviewers independently label the same claim-evidence cases, use `backend/scripts/evaluate_annotation_agreement.py` to report raw observed agreement and Cohen's kappa:

```bash
cd backend
python scripts/evaluate_annotation_agreement.py path/to/double-annotations.json --output annotation-agreement.json
```

The input has an `annotations` array. Each entry requires `case_id`, a pseudonymous `reviewer_id`, and a verdict from the three supported labels. Every case must have exactly two annotations from distinct reviewers. Reviewers should label independently before seeing each other's decisions; resolve disagreements through a documented adjudication process. Cohen's kappa adjusts observed agreement for chance agreement, but can be unstable with small samples or highly imbalanced labels. Report the case count, class distribution, and raw agreement alongside kappa. Agreement does not establish that the labels are factually correct.

## Current limitations and next research work

- Evidence is manually curated; source URLs are metadata and are not fetched automatically.
- Retrieval is still corpus-wide and in-process, so it is intended for a small prototype corpus.
- Cross-encoder reranking is now an optional second-stage adapter. Configure `PROOFLOOP_RERANK_BASE_URL`, `PROOFLOOP_RERANK_API_KEY` and `PROOFLOOP_RERANK_MODEL` for a Cohere-compatible `/rerank` endpoint. It reranks the RRF candidate set and falls back to the RRF ordering if the provider fails or returns invalid results. The adapter is not enabled by default and has not been benchmarked against multilingual human relevance labels. Automatic language identification, token-level code-switch detection, transliteration-aware matching, source authority scoring and contradiction-aware ranking remain future work. Dense retrieval is optional and requires an explicitly configured embeddings endpoint. The evaluation scripts still need a sufficiently sized human-adjudicated held-out dataset.
- Evaluate recall@k, MRR/nDCG, evidence sufficiency, and per-language performance on a held-out, human-reviewed query set before making quality claims.


### Exporting human-adjudicated verification reviews

The read-only endpoint `GET /api/v1/evaluations/verification-dataset` exports a benchmark-shaped JSON payload from persisted human reviews. It maps `CONFIRMED` to `CONTRADICTED` and `INSUFFICIENT_EVIDENCE` to `INSUFFICIENT_EVIDENCE`. It deliberately excludes `OVERTURNED`, because that decision alone cannot distinguish a supported claim from one with insufficient evidence. Reviews without an explicit non-default reviewer label or a written rationale are excluded and counted in the response.

The returned `dataset` and `cases` can be saved as a JSON file and evaluated with:

```powershell
python scripts/evaluate_verification.py path/to/export.json --require-human-labels --output verification-results.json
```

Important limitations: reviewer labels are self-reported, not authenticated identities; this endpoint does not independently validate annotator credentials or adjudication quality. The strict evaluator validates the presence of provenance fields, not their truth. Treat the export as a curated internal review dataset until reviewer identity, annotation protocol, and adjudication quality have been independently established. The export is read-only and does not alter stored reviews.


The review API enforces this requirement server-side as well: a non-generic reviewer handle and a written rationale of at least 12 characters are required. Frontend validation is only a usability aid; direct API clients cannot create benchmark-eligible reviews with blank or generic provenance fields.


### Two-reviewer consensus workflow

Each verification accepts up to two reviews from distinct reviewer labels. The first review moves the case to `AWAITING_SECOND_REVIEW`; the same reviewer cannot submit twice. A second matching decision closes the case with that consensus label. Different decisions set `REVIEW_DISPUTED`; the system does not silently choose a winner. Only two-review consensus cases are included in the human verification dataset export. Reviewer labels remain self-reported and do not establish real-world identity. A disputed case currently requires an external adjudicator/process; it is not automatically resolved by ProofLoop.


A disputed pair can receive one final review from a third, distinct reviewer. That decision closes the case as `ADJUDICATED_BY_THIRD_REVIEWER`; it is recorded separately from two-review consensus. A fourth review is rejected. The third reviewer is the final adjudicator in the exported benchmark case. Reviewer labels are still self-reported, so this workflow provides procedural separation, not identity authentication or a guarantee of unbiased adjudication.


## Confidence calibration evaluation

The verifier's current confidence field is a model-reported score and must not be described as calibrated. For a separate, labelled validation set containing a probability distribution over all three verdicts, fit a post-hoc temperature on validation only:

```bash
cd backend
python scripts/evaluate_calibration.py fit path/to/validation-probabilities.json --output calibration.json
python scripts/evaluate_calibration.py evaluate path/to/held-out-test-probabilities.json --temperature calibration.json --output calibration-test.json
```

Each case must include `gold_verdict` and a `probabilities` object with `SUPPORTED`, `CONTRADICTED`, and `INSUFFICIENT_EVIDENCE` values that sum to one. The report includes NLL, multiclass Brier score, top-label ECE, accuracy, and confidence-threshold coverage/accuracy. The evaluator does not create probabilities from a categorical verdict or prove that the underlying model scores are calibrated. Keep validation and test datasets separate, and do not tune the temperature on the held-out test set.

## Script-level language diagnostics

`POST /api/v1/language/analyze` reports Unicode script counts, token-level dominant scripts and whether Latin and non-Latin scripts are mixed. It deliberately returns `NOT_INFERRED` for language identification: script patterns cannot reliably distinguish English from Romanized Indian languages. Token-level language identification, transliteration generation and language-wise quality validation remain unimplemented.


### Optional cross-encoder reranking

The hybrid retrieval adapter can call a Cohere-compatible rerank API after RRF candidate fusion. It submits only the claim query and retrieved passage texts, validates returned candidate indices and finite relevance scores, and uses the rerank order for the final shortlist. If the endpoint is unconfigured, the RRF order is retained. If the endpoint fails or returns no valid candidates, the system records a warning and safely falls back to RRF. Reranker scores are ranking signals only; they are not support probabilities. Benchmark Recall@K, MRR and nDCG with and without reranking on the same held-out human-labelled multilingual query set before deciding whether to enable it.


## Optional NLI-style evidence signals

When `PROOFLOOP_NLI_BASE_URL`, `PROOFLOOP_NLI_API_KEY`, and
`PROOFLOOP_NLI_MODEL` are all configured, ProofLoop can request an auxiliary
claim/passage relation label: `ENTAILMENT`, `CONTRADICTION`, or `NEUTRAL`.
This is an OpenAI-compatible chat endpoint using an NLI-style classification
prompt, not a locally hosted or benchmark-validated NLI model. Signals are
attached to matching evidence passages for inspection; they do not override the
four-way verifier verdict, confidence, or mandatory human review. Missing,
invalid, or unavailable provider responses produce no signal and a warning.
Evaluate per-language precision/recall against human-adjudicated pairs before
using these signals in any routing or verdict policy.

By default, the external-dataset evaluator does **not** restrict candidate sources to the query's declared language. This makes cross-language candidate retrieval measurable when a query is labelled with one language and its relevant source with another. The `language` field is used for result stratification, not as proof of language identification. Use `--filter-source-language` only for a deliberately monolingual evaluation; the output records this choice in `retrieval_scope`. Report both settings when comparing monolingual and cross-language retrieval.
