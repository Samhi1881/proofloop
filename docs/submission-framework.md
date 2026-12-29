# ProofLoop submission framework

This document maps the submission requirements and judging rubric to the ProofLoop solution. It distinguishes implemented functionality from planned research components so that the submission remains evidence-based.

**Canonical execution plan:** [End-to-end implementation and demo plan](end-to-end-demo-plan.md). It contains the six-criterion mapping, current implementation baseline, staged SOTA technique choices, acceptance criteria, evaluation protocol, demo script and release gates. Use it as the source of truth for delivery status; do not present roadmap items as implemented.

## 1. Solution overview and key features

### Problem
Generative AI systems can produce fluent but unsupported, incomplete, outdated or misleading answers. Ordinary response-quality checks often miss individual factual claims, fail to expose the evidence behind a verdict, and do not test whether a correction actually improves the answer.

### Proposed solution
ProofLoop is a GenAI reliability evaluation and improvement workflow built around **Catch. Verify. Correct.** It evaluates model responses against evidence, makes uncertainty visible, supports human review and retests corrected responses.

### Intended end-to-end workflow
1. Configure a reproducible evaluation experiment.
2. Generate or import adversarial questions, including false-premise, ambiguity, numerical/temporal, multi-hop and insufficient-evidence cases.
3. Review and approve questions before target-model evaluation.
4. Collect target-model responses with model/version, prompt, latency, token usage and run metadata.
5. Segment responses into atomic factual claims.
6. Retrieve relevant evidence and retain source metadata and quotations/snippets.
7. Assess each claim as supported, contradicted, insufficiently supported or conflicting, with an uncertainty estimate that is not described as calibrated until measured on validation data.
8. Route low-confidence or high-impact cases to human review.
9. Generate a minimally changed, evidence-grounded correction.
10. Retest the corrected response and record whether the issue was resolved.
11. Produce traceable Failure Cards and experiment-level evaluation reports.

**Implementation status (29 Dec 2026):** Experiment configuration, provider-backed question generation, human question approval, repeated target-model runs, atomic claim extraction, user-curated evidence ingestion, BM25 passage retrieval, evidence-conditioned LLM verdicts, human review, confirmed Failure Cards, correction drafts, distinct-model retesting, JSON export and stored-record replay are implemented in the development branch. The retrieval layer is lexical and curated-corpus only. Dense multilingual retrieval, web crawling, PDF ingestion, automatic language identification, code-switch detection, transliteration, held-out benchmarks, baseline comparisons and ablations remain incomplete. CI integration tests use mocked provider outputs; no live model experiment or performance benchmark is claimed.

## 2. Technology stack and system architecture

### Current foundation
- **Frontend:** Next.js, React, TypeScript and Tailwind CSS.
- **Backend:** Python and FastAPI.
- **Persistence:** SQLite for local development.
- **Model integration:** OpenAI-compatible chat-completions adapter; provider credentials remain server-side.
- **Quality and delivery:** Pytest, GitHub Actions and Docker Compose.

### Target architecture
- Web dashboard for experiment configuration, review queues, evidence inspection and reports.
- FastAPI orchestration layer for experiment lifecycle, model calls, retrieval, verification and audit events.
- Model adapter layer to allow different target and evaluator models without coupling the workflow to one vendor.
- Evidence retrieval layer with source connectors, document parsing, indexing and provenance metadata.
- Structured persistence for experiments, questions, model runs, claims, evidence items, verdicts, reviewer decisions, corrections and retest outcomes.
- Background workers and a durable queue for long-running batch experiments.
- Monitoring for latency, failures, token usage, cost and retrieval quality.

The current implementation uses a modular FastAPI service, SQLite, a Next.js dashboard, an OpenAI Responses/Chat Completions provider adapter, and BM25 over user-curated text. PostgreSQL, vector search, background workers, tenant isolation and scalable deployment are roadmap items, not current infrastructure.

## 3. GenAI models and components

ProofLoop separates the model being evaluated from models used to support evaluation. This reduces the risk of treating a target model's own explanation as proof of its correctness.

| Component | Role | Required controls |
|---|---|---|
| Adversarial question generator | Creates diverse, realistic test prompts | Schema validation, deduplication, human approval |
| Target model | Produces the response under evaluation | Exact provider/model/version and run settings logged |
| Claim extractor | Converts responses into atomic, independently checkable claims | Preserve context, avoid adding claims, structured output validation |
| Retrieval and evidence ranker | Finds relevant source passages | Source quality, freshness, relevance and provenance |
| Claim verifier | Compares claims against evidence | Explicit verdict taxonomy, evidence citations, uncertainty |
| Correction generator | Produces the smallest justified correction | Must not add unsupported detail; cite supporting evidence |
| Retest evaluator | Checks whether the correction resolves the original issue | Same test conditions where possible; preserve before/after records |

Use model-agnostic interfaces and structured outputs. Select concrete model families only after comparing quality, cost, latency, language coverage and reproducibility on the project's evaluation set. Do not claim a model is state of the art or superior without measured comparisons.

## 4. Data sources and processing approach

### Data categories
- Public, licensed or otherwise authorised reference material from reputable institutions and primary sources.
- Public factual QA and factuality datasets whose licences permit the intended use.
- Carefully authored adversarial prompts covering false premises, ambiguity, temporal facts, numerical reasoning, multi-hop reasoning and cases where evidence is insufficient.
- Human-reviewed examples for language and domain coverage, including Indian English–regional-language code-mixing.

Do not assume a single regional language. Language coverage must be reported per dataset and reviewer capability, with limitations disclosed.

### Processing and quality controls
1. Record dataset name, publisher, version, licence, access date and intended use.
2. Preserve original text and language metadata; do not silently translate code-mixed input into a single language.
3. Deduplicate and identify near-duplicates before splitting.
4. Separate development, validation and held-out test data to reduce leakage.
5. Retain document identifiers, URLs, publication dates, retrieval timestamps and passage offsets.
6. Track source freshness and distinguish primary sources from secondary commentary.
7. Use human annotation guidelines and adjudication for disputed labels.
8. Report sample sizes and denominators for every metric.

No benchmark result should be reported until the dataset, split, annotation process and evaluation run are recorded. Current software integration tests are not language or factuality benchmark evidence.

## 5. Security, privacy and responsible AI

- Keep provider keys and secrets in backend environment configuration or a secrets manager; never expose them to the browser or commit them to Git.
- Collect the minimum user content needed for an evaluation; provide clear retention and deletion policies before accepting sensitive data.
- Use TLS in deployment, access controls, scoped roles, secure session handling and audit logs.
- Treat retrieved documents and model outputs as untrusted data. They must not override system instructions or trigger tools merely because they contain instructions.
- Defend against prompt injection, malicious documents, data exfiltration, unsafe tool calls and cross-tenant data access.
- Do not treat model-generated citations as evidence until the cited source and passage have been independently retrieved and checked.
- Show evidence, provenance, confidence/uncertainty and conflicting sources. Allow abstention when evidence is insufficient.
- Keep human review for ambiguous, high-impact or low-confidence verdicts.
- Evaluate language and dialect coverage, code-mixing, demographic or domain skews, and uneven source availability.
- Avoid presenting automated verdicts as legal, medical or other professional determinations.
- Provide correction history and a way to contest or flag an incorrect verdict.

## 6. Scalability and potential real-world applications

### Potential applications
- Enterprise knowledge assistants and internal copilots.
- Customer-support response quality assurance.
- Education and learning assistants.
- Research and summarisation workflows.
- Public-service information assistants.
- Multilingual assistants that need stronger evidence traceability.

These are potential application areas, not validated deployments or endorsements.

### Scaling strategy
- Start with a modular monolith and well-defined provider/retrieval interfaces.
- Move long-running experiment execution to background workers and a durable queue.
- Use PostgreSQL for multi-user production persistence and an appropriate search/vector index for retrieval.
- Cache immutable document processing and reusable retrieval results with explicit freshness controls.
- Add tenant isolation, quotas, rate limits, cost budgets and per-provider concurrency limits.
- Track throughput, p50/p95 latency, failure rate, cost per evaluated response, retrieval recall and human-review load.
- Support horizontal scaling of stateless API and worker services.
- Version datasets, prompts, models, retrieval configurations and evaluation code for reproducibility.

## 7. Judging rubric mapping

| Criterion | Evidence the submission should provide |
|---|---|
| Problem understanding | A concrete failure taxonomy, user needs and explanation of why response-level checks are insufficient |
| Innovation | Claim-level evidence traceability, adversarial testing, uncertainty-aware verdicts, correction and independent retesting |
| Effective use of GenAI | Clear role separation between generator, target model, extractor, verifier and correction model; measurable component evaluation |
| Technical feasibility | Working demo, architecture, reproducible setup, API contracts, tests, failure handling and honest implementation status |
| Human-centered design | Accessible review workflow, language inclusion, explanations, contestability, uncertainty and human oversight |
| Impact and scalability | Credible use cases, deployment pathway, cost/latency measures and a plan for expanding datasets and languages |

## 8. Minimum evidence package for a credible submission

- Architecture diagram and a short end-to-end demo.
- Reproducible setup instructions and CI results.
- Dataset/source register with licences and split methodology.
- Evaluation protocol and annotation guidelines.
- Baselines and ablations, with sample sizes and confidence intervals where appropriate.
- Error analysis, including false positives, false negatives, abstentions and language-specific limitations.
- Latency and cost measurements.
- Security/privacy threat model and mitigation checklist.
- Clear implemented-versus-planned feature table.

**Submission rule:** Never present planned components, unrun experiments, illustrative examples or target metrics as completed functionality or measured results.
