# Sarvam-105B provider setup

ProofLoop's existing backend adapter supports OpenAI-compatible Chat Completions. Sarvam documents this compatibility for its Token Factory Chat Completions API.

## Configuration

In `backend/.env`:

```dotenv
OPENAI_API_KEY=YOUR_SARVAM_SUBSCRIPTION_KEY
OPENAI_BASE_URL=https://api.sarvam.ai/v2
OPENAI_API_MODE=chat_completions
OPENAI_MODEL=sarvam-105b
```

The existing variable name `OPENAI_API_KEY` is retained for adapter compatibility. Its value is the Sarvam API subscription key. Sarvam accepts the standard Bearer header for Chat Completions.

The backend appends `/chat/completions` to the base URL, resulting in:

`POST https://api.sarvam.ai/v2/chat/completions`

Use the exact model ID `sarvam-105b`. Use the V2 endpoint for new integrations; V1 is legacy.

## First live smoke test

1. Start the backend.
2. Check `GET /api/v1/providers/status` and confirm `configured: true`.
3. Create an experiment with target model `sarvam-105b`.
4. Generate one or more questions and approve at least one.
5. Run the approved question.
6. Confirm the run is saved with a successful status and non-empty response.
7. Save the experiment ID and run ID for the demo log.

Do not claim the smoke test passed until a real response has been received and persisted. A configured provider status only confirms that environment variables are present; it does not validate the key, account access, model availability or billing.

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
