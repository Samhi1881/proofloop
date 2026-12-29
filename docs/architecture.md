# ProofLoop architecture

## Current stack

- **Frontend:** Next.js App Router, React, TypeScript and Tailwind CSS.
- **API:** FastAPI and Pydantic.
- **Persistence:** SQLite for local research runs.
- **Model providers:** OpenAI Responses API by default; optional Chat Completions compatibility mode. Provider credentials remain on the backend.
- **Evidence retrieval:** user-curated text split into passages and ranked with transparent BM25.
- **Research tooling:** pytest and GitHub Actions.

## Implemented data flow

Experiment configuration → LLM adversarial question generation → human question approval → repeated target-model calls → persisted response → LLM atomic claim extraction → BM25 evidence retrieval → evidence-conditioned LLM verdict → human review → confirmed Failure Card → evidence-grounded correction draft → distinct-model retest (requires a verifier model different from the target model).

Each stage stores identifiers linking it to the original experiment/run. Model verdicts remain separate from human review labels.

## Main modules

- `backend/app/main.py`: provider adapter, experiment and model-run endpoints, database bootstrap.
- `backend/app/reliability.py`: evidence store, passage splitting and BM25 retrieval.
- `backend/app/pipeline_api.py`: claim extraction, evidence-conditioned verification, human review, Failure Cards, corrections, retests, metrics, exports and stored replay.
- `backend/app/replay.py`: CLI for stored Failure Card replay.
- `frontend/src/app/page.tsx`: experiment dashboard, evidence ingestion, claim review, Failure Card and correction/retest UI.

## Trust boundaries

- Retrieved passages and model outputs are untrusted data, never instructions.
- The verifier can cite only evidence passage IDs returned by retrieval.
- No matching passage produces INSUFFICIENT_EVIDENCE, not a fabricated contradiction.
- Only human-confirmed contradicted claims create confirmed Failure Cards.
- Retest refuses to use the same model identifier as the original target model.
- Provider secrets are not sent to the browser.

## Research target architecture and staged roadmap

The research target is a claim-level pipeline with lexical + multilingual dense retrieval, Reciprocal Rank Fusion, cross-encoder reranking, evidence-conditioned verification, calibrated abstention and human adjudication. These are proposed enhancements, not all current capabilities. BM25 remains the required baseline; add dense retrieval, reranking, NLI signals or adaptive routing only behind measurable comparisons on held-out, human-labelled data. The first adaptive controller should be transparent and rule-based; a learned policy is future work after sufficient adjudicated observations exist.

The implementation phases, six-criterion rubric mapping, acceptance gates, metrics, five-minute judge demo and demo/submission definitions are maintained in [the end-to-end implementation and demo plan](end-to-end-demo-plan.md).

## Explicit implementation boundaries

The current retriever is lexical BM25 over manually curated text. There is no external crawler, PDF ingestion, dense multilingual embedding, hybrid fusion, reranker, automatic language identification, token-level code-switch detection, transliteration, calibrated NLI classifier, multi-tenant authentication or production rate limiting. Language profiles are metadata and are not evidence of measured language capability. See [security](security.md), [language analysis](../research/indic_language_analysis.md) and [benchmark status](../research/benchmark_results.md).
