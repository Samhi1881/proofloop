# Local setup

## Frontend

Requires Node.js 20.9 or newer.

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

## Backend

Requires Python 3.11 or newer.

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health check: http://localhost:8000/health
API docs: http://localhost:8000/docs

## Provider credentials

Copy `backend/.env.example` to `backend/.env` and configure `OPENAI_API_KEY`, `OPENAI_MODEL`, and optionally `OPENAI_BASE_URL`. The backend supports the OpenAI Responses API (default) and a Chat Completions compatibility mode. Set `OPENAI_API_MODE=responses` for OpenAI or `OPENAI_API_MODE=chat_completions` for providers that implement the compatible endpoint. OpenAI recommends trying Responses for new integrations; model parameter support can vary, so the Responses adapter omits optional sampling parameters. Keep secrets on the backend and never commit `.env` files. The UI can generate five adversarial questions, approve/reject them, and run approved questions against the configured target model. Provider calls require a valid key and model identifier; missing configuration is reported rather than simulated.

## Evidence-grounded review workflow

1. Start the backend and configure the model provider in `backend/.env`.
2. Create an experiment in the dashboard.
3. Generate questions, edit/approve the questions, and execute approved runs.
4. Add authorised reference text in the Evidence Library. Store source title, publisher, URL, language and licence metadata. The current retriever indexes text pasted into this library; it does not crawl arbitrary URLs.
5. For a successful model run, call `POST /api/v1/model-runs/{run_id}/verify`. The pipeline extracts atomic claims, retrieves matching passages with BM25 and asks the configured verifier model for an evidence-constrained verdict.
6. Review each verdict. A Failure Card is created only when a reviewer selects CONFIRMED for a CONTRADICTED claim.
7. Draft a correction from the Failure Card, inspect it, then independently retest it using `POST /api/v1/corrections/{correction_id}/retest`.
8. Inspect experiment records and Failure Cards in the dashboard or API.

### Important current limitations

- Retrieval is BM25 over curated, user-provided passages. Dense multilingual embeddings, cross-encoder reranking, web crawling, PDF ingestion and adaptive retrieval are not implemented yet.
- The verifier is an LLM-assisted assessment conditioned on retrieved evidence. It is not an independently validated NLI model, and human review remains necessary.
- Set `PROOFLOOP_VERIFIER_MODEL` to a model identifier different from the target model. Claim verification can run with the default model but is explicitly labelled as same-model when applicable; independent retesting refuses to proceed unless a distinct evaluator model is configured or explicitly supplied.
- The current API is intended for local research use. It does not yet provide user authentication, multi-tenant isolation, production rate limiting or a production secrets manager. Do not expose it publicly with sensitive data.
- Language profiles are labels, not proof of language identification or measured multilingual performance. Report a language as evaluated only after a documented human-reviewed test set exists.

## Useful API routes

- `POST /api/v1/evidence` — add a source text.
- `GET /api/v1/evidence/search?q=...` — inspect BM25 retrieval.
- `POST /api/v1/model-runs/{run_id}/verify` — extract and verify claims.
- `GET /api/v1/experiments/{experiment_id}/claims` — inspect claims and verdicts.
- `POST /api/v1/verifications/{verification_id}/review` — record human decision.
- `GET /api/v1/failure-cards` — list confirmed Failure Cards.
- `POST /api/v1/failure-cards/{failure_id}/correct` — draft correction.
- `POST /api/v1/corrections/{correction_id}/retest` — independently evaluate correction.
- `GET /api/v1/experiments/{experiment_id}/evaluation` — descriptive metrics from human-adjudicated claims; not a held-out benchmark.

## Docker Compose

Create `backend/.env` from `backend/.env.example` and configure your provider credentials before running Compose. Then, from the repository root:

```bash
docker compose up --build
```

The API stores SQLite data in the named Docker volume. The provider environment file is mounted into the API container only.

## Stored Failure Card replay

From the backend directory, with the same database file configured:

```bash
python -m app.replay FC-<failure-id>
```

This prints stored records and explicitly does not call a model. For a live rerun, create a new experiment/run rather than treating stored replay as reproduction of a stochastic model call.


Provider API references:
- OpenAI recommends the Responses API for new integrations: https://developers.openai.com/api/reference/chat-completions/overview
- Responses API and Chat Completions compatibility should be selected explicitly for the provider being used.
