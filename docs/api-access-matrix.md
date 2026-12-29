# API access-control matrix

## Status and scope

This is the **target authorization policy** for the current FastAPI route inventory, not an implemented security control. As of this document's creation, API routes are unauthenticated and existing business records are not consistently workspace-scoped. The role labels below describe the intended policy only; they do not grant or enforce access. Do not expose the current prototype to an untrusted network or use it for confidential data.

The matrix covers routes declared in `backend/app/main.py` and `backend/app/pipeline_api.py`. The reliability router is mounted under `/api/v1`.

## Role definitions

| Role | Intended capability |
|---|---|
| Owner | Full workspace administration, membership and configuration management, and all research operations. |
| Admin | Manage workspace configuration and research resources; cannot transfer ownership or remove the final owner. |
| Reviewer | Read workspace research and evidence; submit human reviews and language-variant review decisions; create correction/retest records where permitted. |
| Viewer | Read workspace research, evidence, evaluation results, failure cards, and exports. No mutations. |

All roles must be derived from an authenticated session and an active membership in the workspace that owns the requested resource. A client-supplied role or workspace identifier is never an authorization decision.

## Public and operational routes

| Route | Target access | Notes |
|---|---|---|
| `GET /health` | Public | Return only minimal liveness/readiness information; never include secrets, provider credentials, user data, or workspace data. |
| `GET /api/v1/languages` | Public | Static language capability registry only. |
| `GET /api/v1/providers/status` | Owner, Admin | Provider configuration status may reveal deployment details; return no credential values. |
| `POST /api/v1/language/analyze` | Authenticated member (Viewer+) | Stateless text diagnostics; apply abuse and rate limits before public deployment. |

## Experiments and language evaluation

| Route | Target access |
|---|---|
| `GET /api/v1/experiments` | Viewer+ |
| `POST /api/v1/experiments` | Admin+ |
| `GET /api/v1/experiments/{experiment_id}` | Viewer+ |
| `POST /api/v1/experiments/{experiment_id}/matrix` | Admin+ |
| `GET /api/v1/experiments/{experiment_id}/matrix` | Viewer+ |
| `PATCH /api/v1/experiments/{experiment_id}/matrix/{variant_id}/review` | Reviewer+ |
| `GET /api/v1/experiments/{experiment_id}/questions` | Viewer+ |
| `POST /api/v1/experiments/{experiment_id}/questions/generate` | Admin+ |
| `PATCH /api/v1/experiments/{experiment_id}/questions/{question_id}` | Reviewer+ |
| `POST /api/v1/experiments/{experiment_id}/run` | Admin+ |
| `GET /api/v1/experiments/{experiment_id}/runs` | Viewer+ |
| `GET /api/v1/experiments/{experiment_id}/claims` | Viewer+ |
| `GET /api/v1/experiments/{experiment_id}/evaluation` | Viewer+ |
| `GET /api/v1/experiments/{experiment_id}/export` | Admin+ |

## Evidence, verification, review, and failure handling

| Route | Target access |
|---|---|
| `POST /api/v1/checks` | Reviewer+ |
| `POST /api/v1/evidence` | Reviewer+ |
| `GET /api/v1/evidence` | Viewer+ |
| `GET /api/v1/evidence/search` | Viewer+ |
| `POST /api/v1/model-runs/{run_id}/verify` | Reviewer+ |
| `POST /api/v1/verifications/{verification_id}/review` | Reviewer+ |
| `GET /api/v1/evaluations/verification-dataset` | Admin+ |
| `GET /api/v1/evaluations/annotation-agreement` | Admin+ |
| `GET /api/v1/failure-cards` | Viewer+ |
| `GET /api/v1/failure-cards/{failure_id}` | Viewer+ |
| `POST /api/v1/failure-cards/{failure_id}/correct` | Reviewer+ |
| `POST /api/v1/corrections/{correction_id}/retest` | Reviewer+ |
| `GET /api/v1/failure-cards/{failure_id}/replay` | Viewer+ |

## Mandatory resource-scoping rules

1. Resolve the session to an active user; reject missing, expired, revoked, or disabled identities.
2. Resolve active workspace membership server-side and check the route's minimum role.
3. Derive workspace scope from the authorized membership, never from a request-body, query-string, or path parameter supplied as a workspace selector.
4. Scope every experiment lookup and every child-resource lookup through its owning experiment. This includes nested IDs such as question, variant, run, claim, verification, correction, retest, and failure-card IDs; knowing a child ID must not bypass the parent workspace check.
5. Evidence is a separate ownership root. Evidence listing, search, passage retrieval, and claim-evidence joins must enforce the workspace's explicit evidence-sharing policy. Do not leave evidence globally visible by default.
6. Apply the same checks to exports, evaluations, replay, and aggregate queries; these endpoints can disclose the same data as direct record reads.
7. Mutations must enforce CSRF protection for cookie-authenticated sessions and write an audit event for security-relevant changes. Never place credentials, session tokens, CSRF tokens, provider keys, or full evidence content in audit metadata.
8. Return consistent not-found responses for resources outside the caller's workspace to avoid confirming another workspace's identifiers.

## Implementation and acceptance checklist

- [ ] Select the identity provider and deployment origin.
- [ ] Decide single-workspace versus multi-workspace rollout and the policy for assigning existing local records.
- [ ] Decide whether evidence is private to its creator/workspace or shared under an explicit workspace policy.
- [ ] Add authenticated current-user and workspace-membership dependencies.
- [ ] Add workspace ownership columns and indexes to both ownership roots, migrate a backed-up database, and verify all existing rows are assigned deliberately.
- [ ] Convert every route above to role-checked, workspace-scoped queries, including nested-resource traversals and aggregate/export paths.
- [ ] Add tests for unauthenticated access, cross-workspace reads and writes, nested-ID substitution, each role boundary, CSRF, session expiry/revocation, and audit events.
- [ ] Add migration rollback/restore tests and verify old records remain linked correctly.
- [ ] Add identity-aware quotas/rate limiting, managed secrets, retention/deletion controls, TLS deployment, and independent security testing before production use.

A login endpoint or protected frontend is not sufficient. Authentication is complete only when every non-public route and every data-access path enforce the same workspace boundary.
