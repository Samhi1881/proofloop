# ProofLoop

**Catch. Verify. Correct.**

ProofLoop is an open-source research prototype for stress-testing generative AI responses, extracting atomic factual claims, retrieving independent evidence, recording human-reviewed failures, drafting evidence-grounded corrections and retesting them.

> Research honesty is a product feature. A model verdict is provisional; only a human review decision can create a confirmed Failure Card. Metrics are reported only from persisted records with explicit denominators. No live benchmark result is claimed in this repository.

## Implemented in the current development branch

- Next.js / React / TypeScript dashboard.
- FastAPI backend with SQLite persistence.
- OpenAI-compatible target-model adapter, configured for Sarvam-105B through the documented V2 Chat Completions endpoint or for OpenAI through the Responses API.
- Adversarial question generation and human question approval.
- Repeated target-model response capture with latency and token metadata.
- User-curated evidence text ingestion, passage splitting and provenance metadata.
- Opt-in single-page HTTPS HTML ingestion through `POST /api/v1/evidence/ingest-url`; this is not a crawler and does not support PDF ingestion.
- BM25 lexical retrieval with character-trigram contribution.
- Optional OpenAI-compatible dense embeddings with reciprocal-rank fusion (RRF), plus optional Cohere-compatible cross-encoder reranking; both fall back safely when unavailable.
- LLM-assisted atomic claim extraction and evidence-conditioned four-way verdicts.
- Human review decisions stored separately from model verdicts.
- Persistent Failure Cards for human-confirmed contradicted claims.
- Evidence-grounded correction drafts and a separate retest step.
- Descriptive metrics over human-adjudicated claims.
- GitHub Actions backend tests and frontend build.

## Current limitations — read before using

- Evidence can be pasted as text or imported from a single public HTTPS HTML page using the URL-ingestion endpoint. It is not a general web crawler, does not follow redirects, and does not support PDFs. Only ingest material you are authorised to use; retain its source URL and licence metadata.
- URL ingestion applies hostname/IP checks and response-size/content-type limits, but outbound-fetch protections are not a substitute for a hardened egress proxy or a complete DNS-rebinding-resistant deployment. Keep the API local and do not expose URL ingestion to untrusted users.
- BM25 is the default retrieval path. Dense retrieval, RRF fusion and cross-encoder reranking are optional provider-backed paths; they require configuration and held-out evaluation before any quality claim.
- The optional NLI-style signal is a chat-model auxiliary assessment, not a dedicated or benchmark-validated NLI model. The primary verifier remains an LLM-assisted evidence-conditioned assessment. A separate verifier model can be configured.
- The backend exposes a 23-entry language capability registry and native-script / Romanized / code-mixed experiment tracks. These are configuration profiles, not proof of language quality: every entry remains NOT_TESTED until supported by human-reviewed evaluation. Automatic language identification, token-level code-switch detection and transliteration-aware retrieval are not implemented.
- No public benchmark, held-out human-labelled test set, baseline comparison or ablation has been run. See [benchmark status](research/benchmark_results.md).
- Identity, workspace, session and audit schema primitives exist, but authentication and workspace-scoped authorization are not enforced by API routes. The local prototype therefore still has no effective user authentication, tenant isolation or production rate limiting. Do not expose it publicly with sensitive data. See [security posture](docs/security.md).

### Optional dense retrieval

Set `PROOFLOOP_EMBEDDINGS_BASE_URL`, `PROOFLOOP_EMBEDDINGS_API_KEY` and `PROOFLOOP_EMBEDDINGS_MODEL` in the backend environment to enable an OpenAI-compatible embeddings endpoint. The pipeline fuses dense and BM25 rankings with RRF. If no endpoint is configured or it fails, the backend falls back to BM25 and reports the fallback. See [retrieval design and limitations](docs/retrieval.md). Dense retrieval is not a language-quality claim; evaluate the selected model on a held-out, human-adjudicated dataset before making performance claims.

## Sarvam-105B quick configuration

The existing OpenAI-compatible adapter calls Sarvam through V2 Chat Completions. Put your subscription key in `SARVAM_API_KEY` in the repository-root `.env` or `backend/.env`; the backend automatically selects `https://api.sarvam.ai/v2`, `chat_completions` mode and `sarvam-105b`. Set `OPENAI_MODEL=sarvam-105b-conversations` to use the conversational variant. The legacy `OPENAI_API_KEY` setting remains supported. Never commit either `.env` file. See [Sarvam provider setup](docs/providers/sarvam.md).

## Quick start

Requires Python 3.11+ and Node.js 20.9+.

### Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env: OPENAI_API_KEY and OPENAI_MODEL
uvicorn app.main:app --reload --port 8001
```

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The frontend defaults to the local API at http://127.0.0.1:8001; set `NEXT_PUBLIC_API_BASE_URL` before building when using another API host. API docs: http://127.0.0.1:8001/docs.

### End-to-end workflow

1. Configure backend credentials. Never place keys in frontend environment variables.
2. Add authorised reference text in the Evidence Library.
3. Create an experiment, generate and approve questions, then run the target model.
4. Successful runs trigger claim extraction and evidence-conditioned verification.
5. Review provisional machine verdicts. Confirmed contradicted claims create Failure Cards.
6. Draft a correction, inspect it and run the independent retest.
7. Review experiment records and Failure Cards. Human-adjudicated metrics are descriptive, in-sample statistics—not a held-out benchmark.

Detailed instructions: [docs/setup.md](docs/setup.md). Presenter walkthrough: [docs/demo.md](docs/demo.md). Run the Windows preflight with `scripts/demo-preflight.ps1` before presenting.

## Research and responsible AI

- [Literature review](research/literature_review.md)
- [Methodology](research/methodology.md)
- [Baseline registry](research/baseline_registry.yaml)
- [Ablation plan](research/ablation_study.md)
- [Indic language analysis](research/indic_language_analysis.md)
- [Public benchmark protocol and scoring harness](research/public_benchmark_protocol.md)
- [Official dataset downloader](backend/scripts/download_public_benchmarks.py)
- [Benchmark results and NOT RUN register](research/benchmark_results.md)
- [Security and privacy posture](docs/security.md)
- [Submission framework](docs/submission-framework.md)
- [End-to-end implementation and demo plan](docs/end-to-end-demo-plan.md)

## Core research hypothesis

An uncertainty-guided, cross-lingual, evidence-grounded verification framework may improve factual failure detection and correction across Indian English–regional-language code-mixed inputs while maintaining acceptable precision, coverage, latency and cost. This is a hypothesis to test, not a result already established.

## License

Apache-2.0. See [LICENSE](LICENSE).

## Language registry

The backend exposes `GET /api/v1/languages`, a registry of English and the 22 scheduled Indian languages, with native-script, Romanized and code-mixed experiment tracks. The frontend uses this registry for experiment configuration. All entries currently report `NOT_TESTED`; this is intentional until ProofLoop has real, human-reviewed evaluation records.

Provider capability is distinct from measured reliability. Sarvam's current documentation lists Sarvam Translate for 23 languages (22 Indian languages plus English), while Sarvam-105B's documented chat coverage is 10 Indian languages plus English and accepts native-script, Romanized and code-mixed input. The registry exposes these as separate capability fields and does not imply that Sarvam-105B has been validated in every language.

Official coverage references:
- https://docs.sarvam.ai/api/getting-started/supported-languages
- https://docs.sarvam.ai/api/token-factory/models/sarvam-105b

The language registry is a starting inventory, not a quality benchmark. A language should be marked verified only after a documented test set, evidence checks and fluent-speaker review.
