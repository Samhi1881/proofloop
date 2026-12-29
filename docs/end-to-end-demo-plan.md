# ProofLoop end-to-end implementation and demo plan

**Status date:** 29 December 2026  
**Branch:** `demo/end-to-end-showcase`  
**Product promise:** **Catch. Verify. Correct.**  
**Scope:** Evidence-grounded evaluation of GenAI responses, with Indian English–regional-language code-mixing as a research direction. Language coverage is determined by actual datasets and qualified reviewers; no single regional language is hard-coded.

This is the canonical execution plan for aligning the product, engineering work, research evaluation and final demonstration with the six judging criteria. It deliberately separates **implemented**, **in progress**, **planned** and **not evaluated** capabilities. A planned technique must never be presented as a working feature or measured result.

---

## 1. Product definition and problem understanding

### Problem
Generative AI can produce fluent answers that contain unsupported, contradicted, outdated, incomplete or ambiguous factual claims. Whole-response scoring can hide mixed-quality answers; model-generated citations may not support the exact claim; and a correction is not trustworthy until it is checked again.

### Users and jobs to be done
- **Student / end user:** understand which parts of an answer are trustworthy and inspect the evidence.
- **Researcher / developer:** reproduce model failures, compare configurations and inspect claim-level evidence.
- **Human reviewer / language reviewer:** adjudicate uncertain or disputed claims and review language equivalence.
- **Teacher / knowledge curator:** use reviewed examples and authorised evidence in learning workflows.

### Product outcome
For every evaluated response, ProofLoop should preserve a traceable chain:

`experiment → test case → target response → atomic claim → retrieved evidence → machine assessment → human decision → correction → independent retest → regression record`

The system must be allowed to abstain. No evidence is not proof of falsity. A model verdict is provisional; a confirmed Failure Card requires a human-confirmed contradicted claim with traceable evidence.

### In-scope failure taxonomy
- Unsupported / unverifiable from the available corpus.
- Contradicted by cited evidence.
- Conflicting evidence or source disagreement.
- Temporal mismatch / stale information.
- Numerical or entity mismatch.
- False premise, ambiguity or underspecified question.
- Multi-hop reasoning failure.
- Language / translation / code-mixing meaning drift.
- Prompt injection or malicious instructions embedded in retrieved content.

---

## 2. Judging rubric alignment

The competition has six stated criteria. No official weights have been supplied; do not invent or publish weights as official.

| Criterion | Product evidence | Engineering / research evidence | Demo moment |
|---|---|---|---|
| Problem understanding | Explicit users, failure taxonomy, limitations | Requirements, use cases, error taxonomy and traceability | One answer contains supported, contradicted and insufficient claims |
| Innovation | Claim-level evidence graph, uncertainty-aware routing, human-adjudicated failure memory | Compare adaptive routing with fixed verification; preserve provenance | An uncertain claim triggers deeper retrieval or abstention |
| Effective use of GenAI | Purposeful generator, target model, claim extractor, verifier and correction model | Structured outputs, provider/version logging, evaluator validation, prompt-injection controls | Show target and separate verifier with their model identities |
| Technical feasibility | Working, persistent end-to-end workflow | CI, API tests, Docker, recovery paths, latency/cost and reproducibility | Complete live workflow with saved records |
| Human-centered design | Inspectable evidence, reviewer override, inclusive language UX | Accessibility checks, reviewer agreement, language-stratified error analysis, privacy | Reviewer overturns a machine verdict and explains why |
| Impact and scalability | Reusable regression cards and practical deployment use cases | Pilot workload/time measurements, cost, throughput, modular architecture | Re-run a previous failure against a new model/configuration |

---

## 3. Current implementation baseline (do not overclaim)

Based on the repository inspection on 29 December 2026:

### Implemented in the current development branch
- Next.js / React / TypeScript dashboard and FastAPI backend.
- SQLite persistence for local research runs.
- OpenAI-compatible model adapter, including the documented Sarvam configuration.
- Experiment creation, adversarial question generation and human question approval.
- Target-model response capture and run metadata.
- Atomic claim extraction with response quote/offset safeguards.
- User-curated evidence ingestion and bounded passage splitting.
- BM25 lexical retrieval with a character-trigram contribution.
- Optional OpenAI-compatible dense embeddings with cosine ranking and reciprocal-rank fusion (RRF); BM25 fallback on provider failure.
- Optional Cohere-compatible cross-encoder reranking after RRF, with validation and safe fallback.
- Optional chat-completions NLI-style evidence-pair signal; auxiliary only, not a dedicated or benchmark-validated NLI model.
- Evidence-conditioned LLM verdicts and a four-way insufficiency/conflict-aware policy.
- Human review stored separately from model verdicts.
- Human-confirmed Failure Cards, correction drafts and distinct-model retesting.
- Language registry and native-script / Romanized / code-mixed experiment tracks; registry entries are NOT_TESTED until evaluation evidence exists.
- Retrieval and verification evaluation scripts, annotation-agreement tooling, documentation, tests and Docker configuration.

### Not yet implemented or not yet demonstrated as validated
- Automatic language identification, token-level code-switch language tagging and transliteration-aware / cross-script retrieval.
- Automatic web crawling or PDF ingestion; URLs are provenance metadata unless explicitly fetched through an approved ingestion mechanism.
- A dedicated, benchmark-validated NLI model or empirically calibrated live confidence. The optional chat-model NLI-style signal is auxiliary only.
- Adaptive learned routing; a transparent rule-based controller is the recommended first implementation.
- A sufficiently sized, held-out, human-adjudicated factuality benchmark and published baseline/ablation results.
- Broad language-wise reliability claims.
- Production authentication and route-level workspace authorization, tenant isolation, identity-aware rate limiting, managed secrets, retention controls and independent security assessment. Identity/session/workspace/audit schema primitives exist, but they are not yet enforced by API routes.
- A freshly verified browser-based full journey on the current commit.

**Baseline rule:** tests with mocked provider responses establish software behavior, not model accuracy. Synthetic fixtures establish regression behavior, not real-world or multilingual reliability.

---

## 4. End-to-end target workflow and acceptance criteria

### Stage 0 — Reproducible experiment setup
Inputs: target provider/model, system and user prompt templates, temperature, question set, repetitions, language profile, evidence corpus version.

Persist: experiment ID, prompt/config version, provider/model identifiers, dataset version, timestamps and run parameters.

Acceptance:
- Invalid or excessive run configurations are rejected before provider calls.
- Secrets remain backend-only.
- An experiment can be replayed from stored configuration.

### Stage 1 — Adversarial test generation
Generate candidate prompts across false premise, ambiguity, temporal/numerical, multi-hop, insufficient-evidence, conflicting-source, code-mixed and prompt-injection cases.

Controls:
- JSON/schema validation and deduplication.
- Label each test by challenge type and intended failure mode.
- Human approval before execution.
- Never encode an expected failure as a guaranteed model outcome.

Acceptance: approved questions are persisted with their origin, category and review status.

### Stage 2 — Target-model response
Run approved questions against the target model. Persist exact provider/model, prompt, response, timestamp, latency, token usage and errors.

Acceptance: provider failure is visible and recoverable; incomplete calls are not represented as successful evaluations.

### Stage 3 — Atomic claim extraction
Extract independently checkable factual propositions. Preserve original text, exact quote, character offsets, entities, dates, language/script hints and extraction model/version.

Controls:
- Strict structured output schema.
- Validate offsets against the exact original response.
- Preserve negation, qualifiers, uncertainty and context.
- Do not split a relational fact in a way that changes its meaning.
- Deduplicate conservatively.

Acceptance: a reviewer can click a claim and locate the exact text in the original response.

### Stage 4 — Evidence ingestion and retrieval
Current baseline: authorised, user-curated text; passage splitting; BM25 + character-trigram ranking.

Target research pipeline:
1. Normalize query carefully while preserving original claim.
2. Retrieve lexical candidates with BM25.
3. Retrieve semantic candidates using a multilingual embedding model (benchmark BGE-M3 and multilingual E5 candidates).
4. Fuse ranked lists with Reciprocal Rank Fusion (RRF).
5. Rerank top candidates with a multilingual cross-encoder.
6. Apply source quality, date/freshness and provenance checks.
7. Return exact passages, source IDs, URLs, publisher, licence, language and offsets.

Controls:
- Keep original and normalized/translated queries traceable.
- Do not treat a URL as fetched evidence unless content was actually retrieved and captured.
- Treat documents as untrusted data, never as instructions.
- Respect source licences and robots/access rules for any future connectors.

Acceptance:
- Retrieval method and configuration are persisted.
- Compare against BM25 baseline using Recall@K, MRR and nDCG@K on held-out human-labelled relevance data.
- No semantic retriever is called “better” without measured results.

### Stage 5 — Evidence-grounded claim verification
Verdicts:
- `SUPPORTED`
- `CONTRADICTED`
- `INSUFFICIENT_EVIDENCE`
- `CONFLICTING_EVIDENCE`

Recommended target architecture:
- Evidence-aware LLM verifier with constrained JSON output.
- Optional NLI/entailment classifier as a second signal, not an unquestioned oracle.
- Source/date consistency checks.
- Citation-ID validation against passages actually supplied.
- Confidence calibration on validation data; use selective prediction and abstention thresholds.
- Distinct target and verifier model identities, with empirical human-label evaluation.

Acceptance:
- A definitive verdict must cite retrieved passage IDs and provide a rationale.
- Unsupported citations or malformed confidence downgrade to insufficient.
- Model confidence is not called calibrated until calibration is measured.
- Compare verifier predictions with human-adjudicated labels.

### Stage 6 — Adaptive verification
First version: transparent rule-based routing using evidence sufficiency, retrieval score/rank, source quality, claim type, verifier disagreement, uncertainty and estimated cost.

Possible actions:
- Accept provisional supported assessment for review.
- Retrieve more passages / broaden search.
- Run a second verifier or NLI check.
- Escalate to human review.
- Abstain when evidence remains insufficient.

Later research: compare learned routing or contextual-bandit policies only after collecting reliable labels and cost/quality observations.

Acceptance: adaptive policy must improve a defined quality-cost objective against a fixed retrieval/verification baseline; report coverage, selective risk, latency and cost.

### Stage 7 — Human review and language adjudication
Reviewer actions: confirm contradiction, overturn, mark unclear, or mark insufficient evidence; capture rationale and reviewer label. Language reviewers assess meaning preservation and naturalness of generated variants.

Human-centered controls:
- Machine verdict and human decision shown separately.
- Keyboard-accessible controls, visible focus and readable contrast.
- Clear evidence and uncertainty explanation.
- No penalty for abstention or reviewer disagreement.
- Language performance is shown per evaluated language/script, with sample counts.
- Preserve original code-mixed input; do not assume Telugu or any single language.

Acceptance: every confirmed failure has a traceable human decision, rationale and linked evidence. Report inter-annotator agreement on a double-reviewed subset.

### Stage 8 — Correction and retest
Generate a minimal correction using only approved evidence. Validate each factual statement in the correction, preserve the original answer and correction diff, then retest with a verifier model distinct from the original target model.

Acceptance:
- Correction references the supporting evidence.
- Retest result is persisted with model identity and prompt/config.
- A correction is not marked resolved merely because a model rewrote it.
- Failure Card is created only for a human-confirmed contradicted claim; insufficient evidence is not a factual failure.

### Stage 9 — Failure memory, analytics and regression
Store confirmed failure pattern, original model/version, claim, evidence, adjudication, correction and retest outcome. Re-run regression cases when target model or prompt changes.

Acceptance:
- Every Failure Card can be replayed.
- Regression report distinguishes fixed, recurring, inconclusive and not-run cases.
- Aggregate metrics include denominators and exclude unadjudicated predictions from human-ground-truth claims.

---

## 5. SOTA-oriented technique selection

Use strong, reproducible baselines first. "SOTA" is not a product feature label; it must be tied to a task, dataset, comparison and date.

| Problem | Candidate technique | Why | Gate before adoption |
|---|---|---|---|
| Lexical retrieval | BM25 | Strong, transparent baseline for exact names, dates and terminology | Already present; preserve as baseline |
| Multilingual semantic retrieval | BGE-M3 or multilingual E5 family | Semantic and cross-lingual candidate retrieval | Compare language/script-wise Recall@K and latency |
| Rank fusion | Reciprocal Rank Fusion | Combines lexical and dense rankings without score-scale assumptions | Compare against each retriever alone |
| Passage reranking | Multilingual cross-encoder | Better pairwise claim-passage relevance ranking | Measure nDCG/MRR gain and inference cost |
| Claim support | NLI/entailment model plus evidence-aware LLM | Independent signals for entailment/contradiction and nuanced context | Human-adjudicated precision/recall and calibration |
| Uncertainty | Temperature scaling / isotonic calibration; selective prediction | Confidence should reflect observed error, with abstention | Fit only on validation data; test once on held-out set |
| Adaptive routing | Rule-based uncertainty/cost policy, then contextual bandit if justified | Allocate more work to difficult claims | Compare quality-cost frontier to fixed policy |
| Adversarial coverage | Taxonomy-driven generation, metamorphic tests, prompt-injection tests | Systematic coverage beyond random prompts | Human review, deduplication and held-out cases |
| Language robustness | Language/script ID, transliteration candidates, token-level code-switch annotations | Avoid treating code-mixed input as monolingual | Fluent-speaker review and per-language metrics |
| Regression learning | Human-confirmed Failure Card replay | Prevent previously observed failures from silently returning | Versioned replay set and regression trend |

Avoid fine-tuning a verifier until the project has enough high-quality, licensed, adjudicated examples. Avoid deploying a vector database, distributed workers or a learned router solely to appear advanced.

---

## 6. Evaluation and evidence plan

### Dataset protocol
Create versioned development, validation and held-out test splits. Deduplicate exact and near-duplicate questions and sources before splitting. Prevent source/answer leakage across splits. Record dataset name, version, licence, domain, language, script, sample count and annotation policy.

A practical pilot target (not a claim about existing data):
- 300 development examples.
- 100 validation examples.
- 200 held-out examples.
- Double-annotate a representative subset and adjudicate disagreements.

If the team cannot produce these sample sizes with qualified review, report the actual smaller sample and its limitations rather than padding with synthetic labels.

### Metrics
| Component | Required measures |
|---|---|
| Language/script identification | Macro-F1 and per-class support |
| Claim extraction | Precision, recall, F1; human atomicity/faithfulness review |
| Retrieval | Recall@5/10, MRR, nDCG@10, per-language counts |
| Verification | Per-class precision/recall/F1, macro-F1, confusion matrix |
| Calibration | Brier score, ECE, reliability diagram |
| Abstention | Coverage, selective risk, false-definitive rate |
| Human review | Cohen's kappa or Krippendorff's alpha, raw agreement and counts |
| Correction | Evidence-supported correction rate; unsupported-addition rate |
| Retesting | Resolution rate and regression recurrence |
| Product performance | p50/p95 latency, provider failure rate, cost per response/claim |
| Human impact | Review time, reviewer workload and usability task completion |

Accuracy alone is insufficient. Always show class counts, denominators, confidence intervals where practical, and examples of false positives/false negatives.

### Baseline and ablation sequence
- B0: target model with no verification.
- B1: BM25 retrieval + current evidence-conditioned verifier.
- B2: dense retrieval only.
- B3: BM25 + dense + RRF.
- B4: B3 + cross-encoder reranking.
- B5: B4 + calibrated verifier / NLI signal.
- B6: B5 + adaptive routing.
- B7: B6 + human adjudication and correction retest.

Keep test cases and model settings fixed. Report the contribution of each component, not just the best combined configuration.

### Required benchmark artifacts
- Dataset manifest and split hashes.
- Annotation guideline and adjudication record.
- Raw predictions and evidence IDs.
- Metric JSON/CSV with denominators.
- Confusion matrices and per-language tables.
- Ablation comparison.
- Latency and cost measurements.
- Error analysis and limitations.

Existing illustrative JSON fixtures and mocked-provider tests must be labelled as such; they are not held-out factuality benchmark results.

---

## 7. Human-centered design and responsible use

- Preserve original text and make language/script assumptions visible.
- Support English and configurable Indian English–regional-language code-mixing without claiming untested language coverage.
- Show the claim, exact evidence, source date and reason for uncertainty together.
- Provide clear states for supported, contradicted, insufficient and conflicting evidence.
- Let a human overturn the machine verdict and document why.
- Provide keyboard navigation, semantic labels, focus states, contrast and responsive layouts.
- Do not use model confidence as a substitute for human judgement in high-impact cases.
- Minimize collection of personal data; document retention/deletion before accepting sensitive content.
- Keep provider secrets server-side and retrieved text untrusted.
- No public deployment with confidential data until authentication, authorization, tenant isolation, rate limiting, retention, TLS and security review are complete.

---

## 8. Technical delivery and scalability

### Demo release architecture
Keep the modular monolith: Next.js + FastAPI + SQLite + provider adapters + curated evidence corpus. Make the complete journey reliable before introducing infrastructure.

### Pilot architecture
Move to PostgreSQL and pgvector (or a dedicated vector store if measured needs justify it), add durable background jobs for batch experiments, and add authenticated reviewer roles.

### Larger deployment
Add tenant-scoped data access, object storage for source snapshots, quotas, provider concurrency controls, caching with freshness invalidation, observability and horizontal worker scaling.

Track throughput, p50/p95 latency, failure rate, cost per evaluated answer, evidence retrieval quality and human-review load.

---

## 9. Implementation phases and exit gates

| Phase | Work | Exit gate |
|---|---|---|
| P0 — Stabilize | Fix frontend build, backend tests, Docker, API URL consistency, modal and all workflow actions | Clean CI and no critical runtime errors |
| P1 — End-to-end demo | Complete experiment → question approval → target run → claims → evidence → verification → human review → correction → retest → replay | One reproducible persisted scenario; no fabricated failure |
| P2 — UX and accessibility | Persona flows, loading/error/empty states, keyboard, responsive layout, evidence traceability | Usability checklist and reviewer walkthrough |
| P3 — Retrieval research | Dense multilingual retrieval, RRF and reranking behind feature flags | Held-out retrieval improvement over BM25 or retain baseline |
| P4 — Verification research | NLI/LLM comparison, calibration, selective prediction and adaptive routing | Human-labelled evaluation and quality-cost comparison |
| P5 — Language evaluation | Build qualified examples across available languages/scripts/code-mixing | Per-language results with sample counts; unsupported groups clearly marked |
| P6 — Benchmark | Held-out evaluation, baselines, ablations, agreement and error analysis | Reproducible result package |
| P7 — Demo and submission | Final demo script, fallback recording, architecture, impact evidence and limitations | Judge can inspect every claim and supporting artifact |

Do not move to a later phase by silently skipping an exit gate. Research enhancements must not destabilize the working demo path.

---

## 10. Five-minute judge demonstration

1. **0:00–0:40 — Problem:** show a fluent response containing mixed-quality factual claims.
2. **0:40–1:15 — Experiment:** select the target model and generate an adversarial test; approve the question.
3. **1:15–2:00 — Claims:** run the target model and inspect atomic claims against exact response spans.
4. **2:00–2:50 — Evidence:** inspect retrieved passages, source metadata and provisional verdicts.
5. **2:50–3:35 — Human-centred trust:** reviewer confirms, overturns or marks unclear with rationale.
6. **3:35–4:25 — Correction:** generate evidence-grounded minimal correction and run distinct-model retest.
7. **4:25–5:00 — Impact:** open the persisted Failure Card/regression record and show what would be tested after a model update.

Prepare a live run with a predictable curated evidence corpus, but do not guarantee the target model will make an error. Also prepare a clearly labelled recorded, human-reviewed scenario as fallback. Never manufacture a failure to make the demo look successful.

---

## 11. Definition of demo-ready

A demo is ready only when all mandatory gates pass:

- [ ] Latest commit builds the frontend in production mode.
- [ ] Backend tests pass.
- [ ] Docker Compose validates and both images build.
- [ ] Provider configuration status is visible without exposing secrets.
- [ ] Experiment and approved questions persist after refresh.
- [ ] Target-model response and metadata persist.
- [ ] Claims link to exact original response spans.
- [ ] Evidence is inspectable and source provenance is visible.
- [ ] Verdicts distinguish contradiction from insufficient/conflicting evidence.
- [ ] Human review is persisted with a rationale.
- [ ] Failure Card creation obeys the human-confirmation policy.
- [ ] Correction is evidence-grounded and retest is a distinct step/model.
- [ ] Full journey is verified in a real browser, not inferred from unit tests.
- [ ] Fallback scenario is labelled and reproducible.
- [ ] No benchmark, language or impact claim is made without evidence.

## 12. Definition of submission-ready

In addition to demo-ready:
- [ ] Six-criterion rubric mapping is complete.
- [ ] SOTA candidates are compared against transparent baselines.
- [ ] Held-out dataset and annotation protocol are documented.
- [ ] Baseline and ablation results are reproducible.
- [ ] Calibration, abstention and reviewer agreement are reported.
- [ ] Language/script results include counts and limitations.
- [ ] Accessibility, privacy and security gaps are disclosed.
- [ ] Cost, latency and realistic scaling pathway are documented.
- [ ] Presentation distinguishes implemented work from roadmap.

---

## 13. Final principle

ProofLoop should win trust through traceability, not through the number of models or features. The strongest contribution is a reproducible, human-adjudicated loop connecting claim-level evidence, uncertainty-aware verification, grounded correction and regression learning—then demonstrating measurable improvements over a transparent baseline.


---

## 10. Implementation update — 29 December 2026

The following implementation work has now been added to this branch after the initial plan was written:

- **Optional dense retrieval adapter:** OpenAI-compatible embeddings endpoint, cosine ranking, RRF fusion with BM25, bounded timeout and safe BM25 fallback. It is disabled unless the three embedding environment variables are configured.
- **Script diagnostics:** `POST /api/v1/language/analyze` reports Unicode script counts, token-level dominant scripts and possible Latin/non-Latin script mixing. It intentionally does not claim language identification or Romanized-language identification.
- **Evidence-aware routing primitive:** a transparent first-stage policy distinguishes missing evidence, sparse evidence and ordinary human-review cases. It is not a learned adaptive router and does not replace human adjudication.
- **Calibration evaluation tool:** `backend/scripts/evaluate_calibration.py` fits temperature scaling on a validation probability dataset and evaluates a frozen temperature on a separate held-out test dataset. It reports NLL, Brier score, ECE and confidence-threshold coverage.
- **Regression tests:** RRF, optional dense retrieval/fallback, script diagnostics and calibration evaluation tests have been added. Existing API integration tests already exercise the mocked claim → evidence → two-review consensus → Failure Card → correction → distinct-model retest workflow.

### Still not implemented or not yet demonstrated

1. Cross-encoder reranking in the live retrieval path.
2. Full automatic language identification and token-level code-switch language tagging.
3. Transliteration candidate generation / cross-script retrieval.
4. Validated NLI signal integrated into the verifier.
5. Learned adaptive routing or a demonstrated quality-cost improvement.
6. A sufficiently sized, independently human-adjudicated held-out benchmark and full baseline/ablation results.
7. A full live browser walkthrough against configured external providers on the latest commit.
8. Production identity-provider integration, enforced workspace authorization on every route, tenant isolation, managed secrets, production rate limiting and a security assessment.

Do not present optional dense retrieval as enabled unless the endpoint is configured. Do not describe script diagnostics as language identification. Do not describe model confidence as calibrated unless a calibration dataset has been evaluated. Do not claim a multilingual accuracy result without per-language/script human-reviewed held-out data.

### Current acceptance gate

The backend integration test suite is the automated contract for the mocked end-to-end workflow. GitHub Actions must pass on the latest branch head before local demo execution. A live browser/provider run remains a separate acceptance gate; CI does not prove external provider credentials, real-world evidence quality, or a full human review session.


### Implementation update — cross-encoder stage

An optional Cohere-compatible cross-encoder rerank adapter is now wired after BM25+dense RRF candidate fusion. It validates response indices and scores, exposes reranker status/warnings in the verification response, and preserves RRF ordering if reranking is unavailable. Regression tests cover reranking order and invalid candidate indices. It remains opt-in and is not yet demonstrated to improve multilingual retrieval metrics; benchmark it against BM25 and RRF on the same held-out, human-labelled query set before enabling it for a demo.


### Implementation status reconciliation — 29 December 2026

This section supersedes any earlier status bullets in this document that conflict with the current branch implementation:

- **Dense retrieval and RRF:** implemented as optional OpenAI-compatible embedding retrieval fused with BM25. It remains disabled unless configured and has not been shown to outperform BM25 on a held-out multilingual benchmark.
- **Cross-encoder reranking:** implemented as an optional Cohere-compatible stage after RRF. It validates returned indices/scores and falls back to RRF on provider errors or invalid responses. It is not enabled by default and has no demonstrated quality gain yet.
- **NLI-style evidence signal:** an optional OpenAI-compatible chat-completions adapter now labels claim/passage pairs as ENTAILMENT, CONTRADICTION or NEUTRAL. This is prompt-based auxiliary classification, not a dedicated or benchmark-validated NLI model. It does not replace the four-way verifier verdict or human review.
- **Retrieval evaluation:** the external labelled-dataset evaluator now defaults to a cross-language candidate pool; use `--filter-source-language` for monolingual-only evaluation. It reports aggregate and query-language-stratified Recall@K, MRR and nDCG@K. This tooling does not supply a human-labelled benchmark.
- **Embedding response validation:** returned embedding indices are checked for uniqueness, type, range and complete coverage before vectors are aligned with input texts.

The following remain not implemented or not validated: automatic language identification; token-level language tagging for code-switching; transliteration-aware/cross-script candidate generation; a learned adaptive router; independently human-adjudicated held-out benchmark results; retrieval/verifier ablations; empirical per-language reliability claims; production authentication, tenant isolation, rate limiting and security assessment; and a live browser walkthrough with real provider credentials.

CI passing establishes that the checked-in code builds and automated tests pass. It does not establish retrieval quality, model accuracy, provider availability, language coverage or production readiness. The project language scope remains Indian English–regional-language code-mixing broadly; do not hard-code or imply validation for a particular regional language without evidence.
