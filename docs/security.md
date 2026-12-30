# Security and privacy posture

## Current intended deployment
The current build is a local research prototype. It is not production-hardened and must not be exposed publicly with confidential or personal data.

## Implemented safeguards
- Provider API credentials are read by the backend from environment configuration.
- The frontend does not receive provider secrets.
- Pydantic validates key request fields and bounds text lengths.
- An ASGI request-body guard rejects payloads larger than 1 MiB before JSON parsing, including requests without a trustworthy `Content-Length` header.
- Experiment configuration caps target-model calls at 100 per run (`question_count × repetitions`) to bound one-click provider spend.
- SQL queries use parameter binding.
- Retrieved passages are explicitly framed as untrusted data in verifier/correction prompts.
- Model verdicts are separate from human review decisions.
- CORS defaults to localhost and can be configured by environment; origins are parsed and normalized, then deduplicated. Wildcard, empty, malformed, credential-bearing, path-bearing, query-bearing and fragment-bearing origins are rejected while credentialed CORS is enabled.
- SQLite connections enable foreign-key enforcement and a bounded five-second busy timeout to reduce avoidable lock failures.
- API responses include baseline browser security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and a restrictive `Permissions-Policy`). These are defence-in-depth controls, not a substitute for authentication or a frontend content-security policy.
- Container processes run as non-root users; the API data volume is writable by its dedicated service user.
- Container health checks are configured, and Compose waits for the API health check before starting the web service.
- CI builds both backend and frontend container images to catch Dockerfile regressions.

## Important gaps before production
- No user authentication, role-based access control or tenant isolation; the non-root container setup is not an access-control substitute.
- The migration and acceptance plan for workspace authentication, authorization, ownership, sessions, CSRF and audit logging is documented in [access-control design](access_control_design.md); it is a design, not an implemented control. The endpoint-by-endpoint target role policy is in the [API access-control matrix](api-access-matrix.md), also a design only.
- No identity-aware or distributed rate limiting, abuse detection or per-user quota enforcement. The body-size and per-experiment call caps are coarse safeguards, not a substitute for these controls.
- No managed secrets vault or key rotation workflow.
- No retention/deletion controls for user evidence and model responses.
- No comprehensive prompt-injection red-team suite.
- No upload malware scanning or file parser sandbox because file upload is not implemented.
- No security audit, penetration test or formal compliance assessment.
- The evidence URL endpoint fetches one public HTTPS HTML page and rejects redirects, non-HTML responses and oversized responses. It performs hostname/IP checks before fetching, but the HTTP client's later DNS resolution means this is not a complete DNS-rebinding-resistant egress boundary. It is not a general crawler or PDF parser. Keep the endpoint local and do not accept arbitrary untrusted URLs in a public deployment.

Do not claim compliance or production security certification. The container changes improve process isolation and deployment reliability only; they do not make the application production-ready. Before deployment, add authentication, authorisation, tenant-scoped data access, TLS termination, managed secrets, audit logging, retention controls, rate limits, hardened outbound-fetch controls (prefer an egress proxy with DNS/IP pinning and private-network denial) and independent security testing.
