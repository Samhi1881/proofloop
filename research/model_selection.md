# Model selection notes

**Status:** Candidate shortlist only; no model has been benchmarked in this repository yet.

## Selection criteria

1. Licence and redistribution terms.
2. Actual support for target scripts and code-mixed text.
3. Retrieval quality on language-matched and cross-lingual queries.
4. Model size, memory footprint and inference latency.
5. Reproducibility, documentation and model-card quality.
6. Availability of suitable reranker and NLI counterparts.
7. Ability to preserve original text and named entities.

## Candidate roles

| Role | Candidate family | Evaluation required |
|---|---|---|
| Dense retrieval | BGE-M3 | Verify checkpoint, licence, runtime, Indic/code-mix recall |
| Dense retrieval | multilingual-e5 | Verify instruction format, checkpoint licence, language-wise retrieval |
| Sparse retrieval | BM25 | Establish lexical baseline; test transliteration and spelling variation |
| Reranking | multilingual cross-encoder | Select only after paired reranking evaluation |
| Claim extraction | Structured-output LLM adapter | Measure claim completeness, atomicity and language preservation |
| Verification | Multilingual NLI and evidence-conditioned LLM | Calibrate labels against human-reviewed claims |

## Decision rule

Do not select a model solely from leaderboard position. Run a small, linguistically reviewed pilot using the same query/evidence pairs, report per-language results and failure cases, then lock the selected versions for the benchmark. A candidate remains experimental until evaluated.

## Provider integration

Use a server-side provider adapter with OpenAI-compatible request semantics where supported. Record provider, exact model identifier, parameters, latency, token usage and errors. API keys must remain server-side and must never be committed.
