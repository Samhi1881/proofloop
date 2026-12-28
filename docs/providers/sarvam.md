# Sarvam-105B provider setup

ProofLoop's existing backend adapter supports OpenAI-compatible Chat Completions. Sarvam documents this compatibility for its Token Factory Chat Completions API.

## Configuration

Put the key in either the repository-root `.env` or `backend/.env`:

```dotenv
SARVAM_API_KEY=YOUR_SARVAM_SUBSCRIPTION_KEY
```

When `SARVAM_API_KEY` is present, the backend automatically defaults to `https://api.sarvam.ai/v2`, Chat Completions mode and `sarvam-105b`. You can override the model with `OPENAI_MODEL=sarvam-105b-conversations` or set the endpoint/mode explicitly. For backwards compatibility, `OPENAI_API_KEY` remains supported. Sarvam accepts the standard Bearer header for Chat Completions.

The backend appends `/chat/completions` to the base URL, resulting in:

`POST https://api.sarvam.ai/v2/chat/completions`

Use `sarvam-105b` for the flagship reasoning model, or `sarvam-105b-conversations` for the conversational variant. Both are supported on V2; V1 is legacy.

## First live smoke test

Start the backend with the key in its server-side environment, then run:

```bash
python backend/scripts/smoke_sarvam.py
```

The script checks provider status, inserts a small local evidence fixture, calls the live target model through `POST /api/v1/checks`, and confirms that the model response, run metadata and extracted claims were persisted. It prints the experiment/run IDs, verifier identity and provisional verification status. It does not print credentials. Set `PROOFLOOP_API_URL` if the API is not at `http://127.0.0.1:8000`.

Do not claim the smoke test passed until this script completes successfully against a real Sarvam account. A configured provider status only confirms that environment variables are present; it does not validate the key, account access, model availability or billing. The status response also reports the selected provider and model.

## Troubleshooting

- HTTP 403: check the subscription key, account access and model entitlement.
- HTTP 404: check that the base URL is `https://api.sarvam.ai/v2` and the model ID is `sarvam-105b`.
- HTTP 429: respect rate limits and retry later; do not silently discard failed attempts.
- HTTP 5xx or timeout: preserve the failed run and retry explicitly.

Never commit `backend/.env`, paste keys into source code or include credentials in screenshots.

## Official references

- https://docs.sarvam.ai/api/token-factory/chat-completions
- https://docs.sarvam.ai/api-reference/authentication
- https://docs.sarvam.ai/api/token-factory/models/sarvam-105b
