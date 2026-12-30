# ProofLoop system card

## System overview

ProofLoop is an open-source research prototype for stress-testing generative AI responses. It captures model responses, extracts candidate factual claims, retrieves evidence, obtains evidence-conditioned model assessments, supports human adjudication, drafts evidence-grounded corrections and supports a separate retest.

ProofLoop is a workflow and evaluation system, not a truth oracle. Machine verdicts are provisional. A human review decision is required before a contradicted claim becomes a confirmed Failure Card.

## Intended uses

- Research on factual reliability and hallucination detection.
- Controlled comparison of retrieval and verification configurations.
- Human review of claim-evidence pairs.
- Exploratory analysis of correction and retest outcomes.
- Research on Indian English–regional-language code-mixed inputs, subject to language-specific evaluation.

## Out-of-scope uses

- High-stakes decisions about people, health, law, finance or safety.
- Autonomous publication or enforcement based only on model verdicts.
- Claims of universal factual correctness or validated language coverage.
- Public multi-tenant deployment with sensitive data.
- Treating a retrieved passage or model-generated citation as independently authoritative.

## System components

- Target model: generates the response under test.
- Claim extraction: proposes atomic claims and may retain response quote offsets.
- Evidence retrieval: currently supports lexical BM25/character-trigram retrieval, with optional dense and reranking adapters.
- Verifier: evaluates claims against supplied passages; a separately configured provider can be used.
- Human review: records CONFIRMED, OVERTURNED, UNCLEAR or INSUFFICIENT_EVIDENCE decisions.
- Correction/retest: drafts a correction and records a separate retest.
- Analytics: reports persisted workflow and human-adjudicated descriptive metrics.

## Known limitations

- No public benchmark score, held-out ProofLoop evaluation, baseline comparison or ablation result is currently claimed.
- English public benchmarks do not establish Indian-language or code-mixed performance.
- Language registry entries are capability/configuration profiles, not measured reliability results; entries remain NOT_TESTED until human-reviewed evaluation exists.
- BM25 and character-trigram matching are not semantic or transliteration-aware retrieval.
- Optional dense retrieval and reranking require separate configuration and held-out evaluation.
- LLM-based verification can be wrong, biased, inconsistent or vulnerable to prompt injection.
- Human labels can be noisy; reviewer labels are self-reported in the current prototype and are not authenticated identities.
- Website ingestion is limited to one public HTTPS HTML page; it is not a crawler and does not ingest PDFs.
- Authentication, tenant isolation, comprehensive audit controls and production security hardening are incomplete.

## Evaluation status

The repository includes offline scoring support for FEVER, RAGTruth and HaluEval and a protocol for fair baseline comparisons. The scoring harness is not evidence that ProofLoop has been evaluated. Consult [benchmark results](../research/benchmark_results.md) for the current NOT RUN register and update it only from actual prediction artifacts.

## Risk mitigations

- Treat retrieved content as untrusted data, not instructions.
- Downgrade unsupported definitive verdicts to insufficient evidence.
- Keep machine verdicts separate from human decisions.
- Require human review for confirmed Failure Cards.
- Preserve source provenance and exact evidence references.
- Do not expose the local prototype publicly with confidential data.
- Report uncertainty, coverage, sample sizes and limitations alongside metrics.

## Responsible-use note

ProofLoop can assist research and human review, but it cannot guarantee factuality. Users remain responsible for source quality, annotation quality, benchmark protocol and decisions made using its outputs.
