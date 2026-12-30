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
uvicorn app.main:app --reload --port 8001
```

Health check: http://127.0.0.1:8001/health
API docs: http://127.0.0.1:8001/docs

## Configure Sarvam-105B (first target model)

1. Create an API subscription key in the [Sarvam dashboard](https://dashboard.sarvam.ai/).
2. Add it to the repository-root `.env` (the same file used by the standalone Sarvam test) or to `backend/.env`:

```dotenv
SARVAM_API_KEY=YOUR_SARVAM_API_KEY
```

With `SARVAM_API_KEY` set, the backend automatically selects the V2 Chat Completions endpoint and the `sarvam-105b` model. You can optionally set `OPENAI_MODEL=sarvam-105b-conversations` to use the conversational variant. Explicit `OPENAI_BASE_URL` and `OPENAI_API_MODE` values override the defaults. The legacy `OPENAI_API_KEY` setting remains supported for compatibility.

The adapter sends requests to `https://api.sarvam.ai/v2/chat/completions` using Bearer authentication. Use V2 for new integrations; do not append `/chat/completions` to `OPENAI_BASE_URL`.

Official references:
- [Sarvam Chat Completions](https://docs.sarvam.ai/api/token-factory/chat-completions)
- [Sarvam authentication](https://docs.sarvam.ai/api-reference/authentication)
- [Sarvam-105B model](https://docs.sarvam.ai/api/token-factory/models/sarvam-105b)

Keep the key in `backend/.env`. Never paste it into the frontend, source code, screenshots, issues or chat. Do not commit the `.env` file.

## Configure OpenAI instead

For OpenAI, use:

```dotenv
OPENAI_API_KEY=YOUR_OPENAI_API_KEY
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_MODE=responses
OPENAI_MODEL=YOUR_MODEL_ID
```

## End-to-end workflow

1. Configure provider credentials in `backend/.env`.
2. Start the backend and confirm http://127.0.0.1:8001/health returns `{"status":"ok"}`.
3. Open the dashboard at http://localhost:3000 and create an experiment.
4. Generate questions, edit/approve them, and execute approved runs.
5. Add authorised reference material in the Evidence Library. You can paste text with source title, publisher, URL, language and licence metadata, or use **Fetch website and index passages** to ingest one public HTTPS HTML page. URL ingestion does not crawl linked pages, follow redirects, or accept PDFs. Review the extracted text and source metadata before relying on it.
6. For a successful model run, call `POST /api/v1/model-runs/{run_id}/verify`. The pipeline extracts atomic claims, retrieves matching passages with BM25 and asks the configured verifier model for an evidence-constrained verdict.
7. Review each verdict. A Failure Card is created only when a reviewer selects CONFIRMED for a CONTRADICTED claim.
8. Draft a correction from the Failure Card, inspect it, then independently retest it using `POST /api/v1/corrections/{correction_id}/retest`.
9. Inspect experiment records and Failure Cards in the dashboard or API.

### Important current limitations

- The current target adapter is OpenAI-compatible Chat Completions / Responses. Sarvam works through its documented OpenAI-compatible Chat Completions endpoint.
- BM25 with character-trigram matching is the default retrieval path. Optional dense embeddings and cross-encoder reranking require provider configuration. Single-page HTTPS HTML ingestion is supported; general web crawling and PDF ingestion are not.
- The verifier is an LLM-assisted assessment conditioned on retrieved evidence. By default it uses the target provider/model and is not independent. To configure a separate provider, set PROOFLOOP_VERIFIER_API_KEY, PROOFLOOP_VERIFIER_BASE_URL, PROOFLOOP_VERIFIER_API_MODE and PROOFLOOP_VERIFIER_MODEL in backend/.env. The API status endpoint reports whether this separate verifier is configured. This is provider/model separation, not an independently validated NLI model; human review remains necessary.
- The current UI and experiment schema use a language-profile label; they do not prove language identification or measured multilingual performance. Report a language as evaluated only after a documented human-reviewed test set exists.
- The local API is for research use. Workspace and session schema helpers are not enforced as route-level authentication or authorisation. It does not provide effective user authentication, multi-tenant isolation, production rate limiting or a production secrets manager. URL ingestion performs hostname/IP checks and rejects redirects, but is not a substitute for hardened outbound network controls; keep the service local. Do not expose it publicly with sensitive data.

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
