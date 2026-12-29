# Authentication and access-control design

## Current security boundary

ProofLoop is a local research prototype. It currently has no user identity, authentication, authorization, or tenant isolation. Reviewer labels are self-reported metadata, not authenticated identities. CORS, request-size limits, and per-experiment call caps do not provide access control. Do not expose this build to an untrusted network or store confidential data in it.

## Data ownership map

The current SQLite schema is relational but not owner-scoped:

- `experiments` is the natural ownership root.
- `questions`, `model_runs`, and `question_variants` reference an experiment.
- `claims` and `corrections` carry an experiment identifier and reference a run.
- `verifications` reference claims; `claim_evidence` joins claims to evidence passages.
- `human_reviews`, `retests`, and `failure_cards` reference verification, correction, or experiment records.
- `evidence_sources` and `evidence_passages` are currently global and have no owner or workspace key.

A login endpoint alone would not protect data. Every resource lookup, mutation, export, analytics query, and child-resource traversal must enforce ownership at the database query boundary. Global evidence also needs an explicit sharing policy before multiple users can safely coexist.

## Recommended first authenticated deployment

Use a single-workspace, multi-user model with explicit workspace membership rather than a shared API secret:

1. **Identity:** users have immutable IDs and normalized unique email addresses. If local password login is selected, store only Argon2id password hashes.
2. **Sessions:** opaque, cryptographically random server-side sessions; store only a hash of each token. Deliver via Secure, HttpOnly, SameSite cookies. Rotate on login and privilege changes; expire idle and absolute sessions; support logout and revocation.
3. **CSRF:** require a CSRF token on state-changing cookie-authenticated requests and validate Origin/Referer against the configured application origin. CORS is not a CSRF defence.
4. **Workspace membership:** roles are `owner`, `admin`, `reviewer`, and `viewer`. Enforce permissions server-side for every route; frontend visibility is not authorization.
5. **Ownership:** add `workspace_id` to experiments and evidence sources. Derive workspace scope from authenticated membership, never from a client-supplied workspace ID. Scope every query by that workspace. Child resources inherit scope through ownership-checked joins.
6. **Audit:** append immutable events for sign-in failures, session revocation, membership/role changes, evidence creation/deletion, review decisions, exports, and privileged mutations. Never log credentials, session tokens, provider keys, or full evidence content.
7. **Provider credentials:** keep provider credentials server-side. Workspace-level provider configuration must be encrypted at rest or supplied through deployment secrets.
8. **Abuse controls:** after identity exists, add per-user and per-workspace quotas and distributed rate limiting backed by shared storage. Keep request-body and per-experiment call limits as separate coarse safeguards.

## Implemented groundwork (not authentication)

The backend now creates provider-neutral users, workspaces, workspace_memberships, auth_sessions, and audit_events tables during database initialization. Membership roles and status values are constrained by SQLite, normalized email and session-token hashes have uniqueness constraints, foreign keys are enabled by the existing connection helper, and audit events are append-only via database triggers. Schema creation is idempotent and covered by backend tests.

The backend also now has provider-neutral session primitives: cryptographically random opaque session and CSRF tokens, SHA-256 token-hash storage, constant-time CSRF hash comparison, idle and absolute expiry, active-user checks, sliding idle expiry, and session revocation. Workspace membership lookup and role-check helpers query active database membership rather than trusting client-supplied role values. These helpers are unit-tested but are not yet wired into FastAPI dependencies or endpoints.\n\nThis is still not an authentication boundary. No login or OIDC callback, identity proof, cookie issuance, CSRF request middleware/dependency, current-user dependency, route authorization, workspace ownership on existing business tables, or tenant isolation is enabled. Existing API routes remain unauthenticated. Do not expose the service publicly.

## API route policy

The endpoint inventory and intended minimum workspace roles are documented in [API access-control matrix](api-access-matrix.md). Treat that matrix as a target policy, not an active permission system; it must be implemented and tested at every route and query boundary before deployment.

## Migration sequence

Before planning a migration, run the read-only inventory from `backend/`: `python scripts/inspect_access_control.py /path/to/proofloop.db`. It reports table names, column names, foreign-key relationships, row counts, and ownership gaps without printing row contents or modifying the database. The inventory is a planning aid, not proof of tenant isolation.

1. Back up SQLite and run schema inventory on a copy.
2. Create users, workspaces, memberships, sessions, and audit-event tables.
3. For a single-user migration, create one owner and workspace, then assign existing experiments and evidence to that workspace. Require an explicit operator decision for evidence that should not be retained or shared.
4. Add workspace indexes and ownership-aware query helpers. Convert every endpoint—including nested IDs, list endpoints, search, exports, failure-card replay, evaluations, and analytics—to use those helpers.
5. Test unauthenticated access, cross-workspace reads/writes, nested-resource ID substitution, role boundaries, CSRF, session expiry/revocation, and audit events.
6. Add migration rollback/restore tests and verify old records remain linked correctly.
7. Only then enable multi-user deployment. Keep local-development mode explicit and never mistake it for production security.

## Decisions required before implementation

- Identity provider: local email/password or an organization identity provider (OIDC).
- Deployment topology and public application origin.
- Whether evidence is private to its creator/workspace or intentionally shared.
- Whether the first deployment is single-workspace or multi-workspace.
- Operator policy for assigning existing local research data to the first workspace.

## Acceptance criteria

Authentication is not complete until every non-public API route is protected, every read and write is scoped to an authorized workspace, role checks are tested, sessions can be revoked, CSRF is covered, audit events are recorded, and migration/restore tests pass. A successful login test alone is insufficient.


## Workspace ownership migration groundwork

`backend/app/ownership_migration.py` provides an explicit migration primitive for the existing ownership roots: `experiments` and `evidence_sources`. It requires an operator-selected active workspace ID, adds nullable foreign-key ownership columns and indexes when absent, and assigns only currently-unowned rows. Existing non-NULL workspace assignments are preserved. The operation uses a savepoint and rolls back its schema/data changes on failure.

Run this only against a backed-up database after deciding which workspace should own the existing records. The function returns per-root assigned and unassigned counts. It does not silently choose a workspace, does not make ownership columns non-null, and does not turn on API authorization. Child records continue to inherit their scope through the owning experiment or evidence source.

The read-only inventory now checks more than column presence: it reports unassigned root rows and verifies the `workspace_id` foreign key to `workspaces.id`. Its `safe_for_multi_tenant_use` field remains a schema/data-inventory signal only; it is not proof that endpoint queries enforce tenant isolation.
