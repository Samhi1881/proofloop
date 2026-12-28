"""Provider-neutral identity and workspace schema primitives.

Authentication is intentionally not enabled by this module. It creates the
relational foundation only; API routes remain in local-prototype mode until
an identity provider and complete workspace-scoped authorization are shipped.
"""
import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from uuid import uuid4


WORKSPACE_ROLES = ("owner", "admin", "reviewer", "viewer")


def ensure_schema(db: sqlite3.Connection):
    """Create identity, membership, session and audit tables idempotently."""
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        email TEXT NOT NULL,
        email_normalized TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'ACTIVE'
            CHECK (status IN ('ACTIVE', 'DISABLED')),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS workspaces (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'ACTIVE'
            CHECK (status IN ('ACTIVE', 'SUSPENDED', 'ARCHIVED')),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS workspace_memberships (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        role TEXT NOT NULL CHECK (role IN ('owner', 'admin', 'reviewer', 'viewer')),
        status TEXT NOT NULL DEFAULT 'ACTIVE'
            CHECK (status IN ('ACTIVE', 'REVOKED')),
        created_at TEXT NOT NULL,
        UNIQUE (workspace_id, user_id)
    );

    CREATE TABLE IF NOT EXISTS auth_sessions (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        token_hash TEXT NOT NULL UNIQUE,
        csrf_token_hash TEXT NOT NULL,
        created_at TEXT NOT NULL,
        last_seen_at TEXT NOT NULL,
        idle_expires_at TEXT NOT NULL,
        absolute_expires_at TEXT NOT NULL,
        revoked_at TEXT
    );

    CREATE TABLE IF NOT EXISTS audit_events (
        id TEXT PRIMARY KEY,
        workspace_id TEXT REFERENCES workspaces(id) ON DELETE SET NULL,
        actor_user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
        event_type TEXT NOT NULL,
        resource_type TEXT NOT NULL DEFAULT '',
        resource_id TEXT NOT NULL DEFAULT '',
        metadata_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_memberships_user_status
        ON workspace_memberships(user_id, status);
    CREATE INDEX IF NOT EXISTS idx_memberships_workspace_status
        ON workspace_memberships(workspace_id, status);
    CREATE INDEX IF NOT EXISTS idx_sessions_user_expiry
        ON auth_sessions(user_id, absolute_expires_at);
    CREATE INDEX IF NOT EXISTS idx_audit_workspace_created
        ON audit_events(workspace_id, created_at);

    CREATE TRIGGER IF NOT EXISTS audit_events_no_update
    BEFORE UPDATE ON audit_events
    BEGIN
        SELECT RAISE(ABORT, 'audit events are immutable');
    END;

    CREATE TRIGGER IF NOT EXISTS audit_events_no_delete
    BEFORE DELETE ON audit_events
    BEGIN
        SELECT RAISE(ABORT, 'audit events are immutable');
    END;
    """)



def _utc_now(value=None):
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("Session timestamps must be timezone-aware.")
    return current.astimezone(timezone.utc)


def _iso(value):
    return value.isoformat(timespec="microseconds")


def _token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db, user_id, *, now=None, idle_ttl=timedelta(minutes=30),
                   absolute_ttl=timedelta(hours=12)):
    """Create an opaque session; return raw secrets once for secure cookie delivery."""
    current = _utc_now(now)
    if idle_ttl <= timedelta(0) or absolute_ttl <= timedelta(0):
        raise ValueError("Session lifetimes must be positive.")
    if idle_ttl > absolute_ttl:
        raise ValueError("Idle session lifetime cannot exceed absolute lifetime.")
    user = db.execute(
        "SELECT id, status FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if user is None or user["status"] != "ACTIVE":
        raise ValueError("Only active users can receive sessions.")

    session_token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    session_id = str(uuid4())
    db.execute(
        """INSERT INTO auth_sessions
        (id,user_id,token_hash,csrf_token_hash,created_at,last_seen_at,
         idle_expires_at,absolute_expires_at)
        VALUES (?,?,?,?,?,?,?,?)""",
        (session_id, user_id, _token_hash(session_token),
         _token_hash(csrf_token), _iso(current), _iso(current),
         _iso(current + idle_ttl), _iso(current + absolute_ttl)),
    )
    return {
        "session_id": session_id,
        "session_token": session_token,
        "csrf_token": csrf_token,
        "idle_expires_at": _iso(current + idle_ttl),
        "absolute_expires_at": _iso(current + absolute_ttl),
    }


def resolve_session(db, session_token, *, now=None, idle_ttl=timedelta(minutes=30)):
    """Resolve and slide a valid session; return None for every invalid state."""
    if not isinstance(session_token, str) or not session_token:
        return None
    current = _utc_now(now)
    row = db.execute(
        """SELECT s.id AS session_id, s.user_id, s.csrf_token_hash,
                  s.idle_expires_at, s.absolute_expires_at, s.revoked_at,
                  u.email, u.display_name, u.status AS user_status
           FROM auth_sessions s JOIN users u ON u.id = s.user_id
           WHERE s.token_hash = ?""",
        (_token_hash(session_token),),
    ).fetchone()
    if row is None or row["revoked_at"] is not None or row["user_status"] != "ACTIVE":
        return None
    if row["idle_expires_at"] <= _iso(current) or row["absolute_expires_at"] <= _iso(current):
        return None
    next_idle_expiry = min(current + idle_ttl, datetime.fromisoformat(row["absolute_expires_at"]))
    db.execute(
        "UPDATE auth_sessions SET last_seen_at=?, idle_expires_at=? WHERE id=?",
        (_iso(current), _iso(next_idle_expiry), row["session_id"]),
    )
    return {
        "session_id": row["session_id"],
        "user_id": row["user_id"],
        "email": row["email"],
        "display_name": row["display_name"],
        "csrf_token_hash": row["csrf_token_hash"],
    }


def verify_csrf_token(session, supplied_token):
    """Constant-time comparison against the CSRF token hash held server-side."""
    if not session or not isinstance(supplied_token, str) or not supplied_token:
        return False
    return hmac.compare_digest(
        session["csrf_token_hash"], _token_hash(supplied_token)
    )


def revoke_session(db, session_token, *, now=None):
    """Revoke one session without storing or returning its bearer token."""
    if not isinstance(session_token, str) or not session_token:
        return False
    current = _iso(_utc_now(now))
    cursor = db.execute(
        """UPDATE auth_sessions SET revoked_at=?
           WHERE token_hash=? AND revoked_at IS NULL""",
        (current, _token_hash(session_token)),
    )
    return cursor.rowcount == 1



def get_workspace_membership(db, user_id, workspace_id):
    """Return an active membership only when both user and workspace are active."""
    return db.execute(
        """SELECT m.id, m.workspace_id, m.user_id, m.role
           FROM workspace_memberships m
           JOIN users u ON u.id = m.user_id
           JOIN workspaces w ON w.id = m.workspace_id
           WHERE m.user_id=? AND m.workspace_id=?
             AND m.status='ACTIVE' AND u.status='ACTIVE' AND w.status='ACTIVE'""",
        (user_id, workspace_id),
    ).fetchone()


def require_workspace_role(db, user_id, workspace_id, allowed_roles):
    """Return membership or raise PermissionError; never trust a client role."""
    allowed = set(allowed_roles)
    if not allowed or not allowed.issubset(WORKSPACE_ROLES):
        raise ValueError("Allowed roles must be a non-empty subset of workspace roles.")
    membership = get_workspace_membership(db, user_id, workspace_id)
    if membership is None or membership["role"] not in allowed:
        raise PermissionError("An active workspace membership with the required role is required.")
    return membership



_SENSITIVE_AUDIT_KEYS = {
    "password", "password_hash", "token", "session_token", "csrf_token",
    "authorization", "cookie", "secret", "api_key", "access_token",
    "refresh_token", "credential",
}


def _reject_sensitive_audit_values(value, path="metadata"):
    if isinstance(value, dict):
        for key, nested in value.items():
            normalized = str(key).casefold().replace("-", "_")
            if normalized in _SENSITIVE_AUDIT_KEYS:
                raise ValueError(f"Sensitive audit metadata field is not allowed: {path}.{key}")
            _reject_sensitive_audit_values(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, nested in enumerate(value):
            _reject_sensitive_audit_values(nested, f"{path}[{index}]")
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise ValueError(f"Audit metadata must contain JSON-compatible values: {path}")


def record_audit_event(db, event_type, *, actor_user_id=None, workspace_id=None,
                       resource_type="", resource_id="", metadata=None, now=None):
    """Append a bounded audit event while rejecting credential-bearing metadata."""
    import json
    import re

    if not isinstance(event_type, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{1,79}", event_type):
        raise ValueError("Audit event type must be a stable uppercase identifier.")
    if not isinstance(resource_type, str) or len(resource_type) > 80:
        raise ValueError("Audit resource type must be a string of at most 80 characters.")
    if not isinstance(resource_id, str) or len(resource_id) > 160:
        raise ValueError("Audit resource ID must be a string of at most 160 characters.")
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        raise ValueError("Audit metadata must be a JSON object.")
    _reject_sensitive_audit_values(metadata)
    try:
        encoded = json.dumps(metadata, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("Audit metadata must be finite, JSON-serializable data.") from exc
    if len(encoded.encode("utf-8")) > 16_384:
        raise ValueError("Audit metadata exceeds the 16 KiB limit.")

    event_id = str(uuid4())
    db.execute(
        """INSERT INTO audit_events
        (id, workspace_id, actor_user_id, event_type, resource_type,
         resource_id, metadata_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (event_id, workspace_id, actor_user_id, event_type,
         resource_type, resource_id, encoded, _iso(_utc_now(now))),
    )
    return event_id



def get_workspace_experiment(db, user_id, workspace_id, experiment_id, allowed_roles=None):
    """Fetch an experiment only through an active workspace membership."""
    roles = WORKSPACE_ROLES if allowed_roles is None else allowed_roles
    require_workspace_role(db, user_id, workspace_id, roles)
    return db.execute(
        "SELECT * FROM experiments WHERE id=? AND workspace_id=?",
        (experiment_id, workspace_id),
    ).fetchone()


def get_workspace_evidence_source(db, user_id, workspace_id, source_id, allowed_roles=None):
    """Fetch an evidence source only through an active workspace membership."""
    roles = allowed_roles or WORKSPACE_ROLES
    require_workspace_role(db, user_id, workspace_id, roles)
    return db.execute(
        "SELECT * FROM evidence_sources WHERE id=? AND workspace_id=?",
        (source_id, workspace_id),
    ).fetchone()


def list_workspace_experiments(db, user_id, workspace_id):
    """List only experiments belonging to an actively accessible workspace."""
    require_workspace_role(db, user_id, workspace_id, WORKSPACE_ROLES)
    return db.execute(
        "SELECT * FROM experiments WHERE workspace_id=? ORDER BY created_at DESC",
        (workspace_id,),
    ).fetchall()
