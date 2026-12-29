from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from app import access_control


def make_db():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    access_control.ensure_schema(db)
    return db


def seed_user_workspace(db, *, user_status="ACTIVE", workspace_status="ACTIVE", role="reviewer"):
    now = "2026-12-29T00:00:00+00:00"
    db.execute(
        "INSERT INTO users (id,email,email_normalized,display_name,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
        ("user-1", "reviewer@example.org", "reviewer@example.org", "Reviewer", user_status, now, now),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,status,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("workspace-1", "Research", workspace_status, now, now),
    )
    db.execute(
        "INSERT INTO workspace_memberships (id,workspace_id,user_id,role,status,created_at) VALUES (?,?,?,?,?,?)",
        ("membership-1", "workspace-1", "user-1", role, "ACTIVE", now),
    )


def test_session_tokens_are_hashed_and_csrf_is_verified():
    db = make_db()
    seed_user_workspace(db)
    current = datetime(2026, 12, 29, tzinfo=timezone.utc)
    session = access_control.create_session(db, "user-1", now=current)
    stored = db.execute("SELECT token_hash,csrf_token_hash FROM auth_sessions").fetchone()
    assert session["session_token"] not in (stored["token_hash"], stored["csrf_token_hash"])
    assert len(stored["token_hash"]) == 64
    resolved = access_control.resolve_session(db, session["session_token"], now=current + timedelta(minutes=1))
    assert resolved["user_id"] == "user-1"
    assert access_control.verify_csrf_token(resolved, session["csrf_token"]) is True
    assert access_control.verify_csrf_token(resolved, "wrong-token") is False


def test_session_expiry_revocation_and_disabled_user_are_enforced():
    db = make_db()
    seed_user_workspace(db)
    current = datetime(2026, 12, 29, tzinfo=timezone.utc)
    session = access_control.create_session(db, "user-1", now=current, idle_ttl=timedelta(minutes=5))
    assert access_control.resolve_session(db, session["session_token"], now=current + timedelta(minutes=6)) is None
    assert access_control.revoke_session(db, session["session_token"], now=current + timedelta(minutes=1)) is True
    assert access_control.revoke_session(db, session["session_token"], now=current + timedelta(minutes=2)) is False
    assert access_control.resolve_session(db, session["session_token"], now=current + timedelta(minutes=2)) is None
    db.execute("UPDATE users SET status='DISABLED' WHERE id='user-1'")
    with pytest.raises(ValueError, match="active users"):
        access_control.create_session(db, "user-1", now=current)


def test_session_lifetimes_must_be_positive_and_idle_not_exceed_absolute():
    db = make_db()
    seed_user_workspace(db)
    current = datetime(2026, 12, 29, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="positive"):
        access_control.create_session(db, "user-1", now=current, idle_ttl=timedelta(0))
    with pytest.raises(ValueError, match="cannot exceed"):
        access_control.create_session(db, "user-1", now=current, idle_ttl=timedelta(hours=2), absolute_ttl=timedelta(hours=1))


def test_workspace_roles_require_active_membership_and_valid_role():
    db = make_db()
    seed_user_workspace(db, role="reviewer")
    membership = access_control.require_workspace_role(db, "user-1", "workspace-1", {"reviewer", "admin"})
    assert membership["role"] == "reviewer"
    with pytest.raises(PermissionError):
        access_control.require_workspace_role(db, "user-1", "workspace-1", {"owner"})
    with pytest.raises(ValueError, match="non-empty subset"):
        access_control.require_workspace_role(db, "user-1", "workspace-1", set())
    with pytest.raises(ValueError, match="non-empty subset"):
        access_control.require_workspace_role(db, "user-1", "workspace-1", {"superuser"})
    db.execute("UPDATE workspace_memberships SET status='REVOKED' WHERE id='membership-1'")
    with pytest.raises(PermissionError):
        access_control.require_workspace_role(db, "user-1", "workspace-1", {"reviewer"})


def test_inactive_user_or_workspace_cannot_use_membership():
    db = make_db()
    seed_user_workspace(db, workspace_status="SUSPENDED")
    assert access_control.get_workspace_membership(db, "user-1", "workspace-1") is None
    db.execute("UPDATE workspaces SET status='ACTIVE' WHERE id='workspace-1'")
    db.execute("UPDATE users SET status='DISABLED' WHERE id='user-1'")
    assert access_control.get_workspace_membership(db, "user-1", "workspace-1") is None


def test_audit_events_are_immutable_and_reject_credentials():
    db = make_db()
    seed_user_workspace(db)
    event_id = access_control.record_audit_event(
        db, "REVIEW_SUBMITTED", actor_user_id="user-1", workspace_id="workspace-1",
        resource_type="verification", resource_id="ver-1",
        metadata={"decision": "CONFIRMED", "review_count": 1},
    )
    event = db.execute("SELECT * FROM audit_events WHERE id=?", (event_id,)).fetchone()
    assert json.loads(event["metadata_json"]) == {"decision": "CONFIRMED", "review_count": 1}
    with pytest.raises(ValueError, match="Sensitive audit metadata"):
        access_control.record_audit_event(db, "SESSION_CREATED", metadata={"session_token": "secret"})
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        db.execute("UPDATE audit_events SET event_type='CHANGED' WHERE id=?", (event_id,))
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        db.execute("DELETE FROM audit_events WHERE id=?", (event_id,))


def test_audit_metadata_is_bounded_and_json_safe():
    db = make_db()
    with pytest.raises(ValueError, match="16 KiB"):
        access_control.record_audit_event(db, "LARGE_EVENT", metadata={"detail": "x" * 17000})
    with pytest.raises(ValueError, match="finite"):
        access_control.record_audit_event(db, "INVALID_EVENT", metadata={"score": float("nan")})
