# Model selection and provider configuration

**Status:** Candidate shortlist only. No live model has been benchmarked in this repository.

## Selection criteria

1. Licence and redistribution terms.
2. Actual support for target scripts and code-mixed text.
3. Retrieval quality on language-matched and cross-lingual queries.
4. Model size, memory footprint, inference latency and cost.
5. Reproducibility, documentation and model-card quality.
6. Availability of suitable reranker and NLI counterparts.
7. Ability to preserve original text, negation, numbers and named entities.
8. Separation between target model and evaluator model.

## Candidate roles

| Role | Candidate family | Evaluation required |
|---|---|---|
| Dense retrieval | BGE-M3 | Verify checkpoint, licence, runtime and Indic/code-mix recall |
| Dense retrieval | multilingual-e5 | Verify instruction format, checkpoint licence and language-wise retrieval |
| Sparse retrieval | BM25 | Current transparent lexical baseline; test transliteration and spelling variation |
| Reranking | multilingual cross-encoder | Select only after paired reranking evaluation |
| Claim extraction | Structured-output LLM adapter | Measure completeness, atomicity and language preservation |
| Verification | Multilingual NLI and evidence-conditioned LLM | Calibrate against human-reviewed claims |
| Correction | Evidence-constrained LLM | Measure unsupported additions and correction success |

## Current provider adapter

- OpenAI Responses API is the default integration mode.
- Set `OPENAI_API_MODE=chat_completions` for compatible providers that expose the Chat Completions endpoint.
- `OPENAI_MODEL` selects the target/generation model.
- `PROOFLOOP_VERIFIER_MODEL` can select a distinct model for verification and retesting.
- The retest endpoint requires a model identifier different from the original target model.
- No model identifier is hard-coded as a recommendation; the model must be available to the user's provider account.

OpenAI recommends trying the Responses API for new integrations; see https://developers.openai.com/api/reference/chat-completions/overview.

## Decision rule

Do not select a model solely from leaderboard position. Run a linguistically reviewed pilot using the same query/evidence pairs, report per-language results and failure cases, then lock selected versions for the benchmark. A candidate remains experimental until evaluated.

## Current measured status

No live provider call has been executed. No model has a measured ProofLoop factuality score, multilingual score, cost-per-claim or latency benchmark in this repository.
