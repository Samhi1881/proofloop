from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.access_control import ensure_schema


def test_identity_schema_is_idempotent_and_enforces_roles(tmp_path):
    database = tmp_path / "identity.db"
    db = sqlite3.connect(database)
    db.execute("PRAGMA foreign_keys = ON")

    ensure_schema(db)
    ensure_schema(db)

    tables = {
        row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    assert {"users", "workspaces", "workspace_memberships", "auth_sessions", "audit_events"} <= tables

    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u1", "Owner@Example.org", "owner@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w1", "Research", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspace_memberships (id,workspace_id,user_id,role,created_at) VALUES (?,?,?,?,?)",
        ("m1", "w1", "u1", "owner", "now"),
    )
    db.commit()

    try:
        db.execute(
            "INSERT INTO workspace_memberships (id,workspace_id,user_id,role,created_at) VALUES (?,?,?,?,?)",
            ("m2", "w1", "u1", "superuser", "now"),
        )
        assert False, "Unsupported roles must be rejected by SQLite."
    except sqlite3.IntegrityError:
        pass

    db.close()


def test_identity_schema_enforces_unique_normalized_email_and_session_hash(tmp_path):
    db = sqlite3.connect(tmp_path / "constraints.db")
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u1", "a@example.org", "a@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w1", "Workspace", "now", "now"),
    )
    db.execute(
        "INSERT INTO auth_sessions (id,user_id,token_hash,csrf_token_hash,created_at,last_seen_at,idle_expires_at,absolute_expires_at) VALUES (?,?,?,?,?,?,?,?)",
        ("s1", "u1", "token-hash", "csrf-hash", "now", "now", "later", "later"),
    )
    db.commit()

    try:
        db.execute(
            "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
            ("u2", "A@example.org", "a@example.org", "now", "now"),
        )
        assert False, "Normalized email must be unique."
    except sqlite3.IntegrityError:
        pass

    try:
        db.execute(
            "INSERT INTO auth_sessions (id,user_id,token_hash,csrf_token_hash,created_at,last_seen_at,idle_expires_at,absolute_expires_at) VALUES (?,?,?,?,?,?,?,?)",
            ("s2", "u1", "token-hash", "another-csrf", "now", "now", "later", "later"),
        )
        assert False, "Session token hashes must be unique."
    except sqlite3.IntegrityError:
        pass
    db.close()
