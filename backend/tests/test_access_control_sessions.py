from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.access_control import (
    create_session,
    ensure_schema,
    resolve_session,
    revoke_session,
    verify_csrf_token,
)


def make_database(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.execute(
        "INSERT INTO users (id,email,email_normalized,display_name,created_at,updated_at) VALUES (?,?,?,?,?,?)",
        ("user-1", "person@example.org", "person@example.org", "Person", "now", "now"),
    )
    db.commit()
    return db


def test_session_tokens_are_opaque_hashed_and_revocable(tmp_path):
    db = make_database(tmp_path / "sessions.db")
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)

    issued = create_session(db, "user-1", now=now)
    stored = db.execute(
        "SELECT token_hash, csrf_token_hash FROM auth_sessions WHERE id=?",
        (issued["session_id"],),
    ).fetchone()

    assert issued["session_token"] not in stored["token_hash"]
    assert issued["csrf_token"] not in stored["csrf_token_hash"]
    assert len(issued["session_token"]) >= 40

    session = resolve_session(db, issued["session_token"], now=now + timedelta(minutes=1))
    assert session["user_id"] == "user-1"
    assert verify_csrf_token(session, issued["csrf_token"]) is True
    assert verify_csrf_token(session, "incorrect-token") is False
    assert verify_csrf_token(None, issued["csrf_token"]) is False

    assert revoke_session(db, issued["session_token"], now=now + timedelta(minutes=2)) is True
    assert resolve_session(db, issued["session_token"], now=now + timedelta(minutes=3)) is None
    assert revoke_session(db, issued["session_token"], now=now + timedelta(minutes=4)) is False
    db.close()


def test_session_idle_and_absolute_expiry_are_enforced(tmp_path):
    db = make_database(tmp_path / "expiry.db")
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    issued = create_session(
        db, "user-1", now=now,
        idle_ttl=timedelta(minutes=5),
        absolute_ttl=timedelta(hours=1),
    )

    assert resolve_session(
        db, issued["session_token"], now=now + timedelta(minutes=4)
    ) is not None
    assert resolve_session(
        db, issued["session_token"], now=now + timedelta(minutes=10)
    ) is None

    second = create_session(db, "user-1", now=now)
    assert resolve_session(
        db, second["session_token"], now=now + timedelta(hours=12)
    ) is None
    db.close()


def test_session_creation_rejects_inactive_users_and_invalid_lifetimes(tmp_path):
    db = make_database(tmp_path / "inactive.db")
    db.execute("UPDATE users SET status='DISABLED' WHERE id='user-1'")
    db.commit()

    try:
        create_session(db, "user-1")
        assert False, "Disabled users must not receive sessions."
    except ValueError:
        pass

    db.execute("UPDATE users SET status='ACTIVE' WHERE id='user-1'")
    db.commit()
    try:
        create_session(
            db, "user-1",
            idle_ttl=timedelta(hours=2),
            absolute_ttl=timedelta(hours=1),
        )
        assert False, "Idle lifetime cannot exceed absolute lifetime."
    except ValueError:
        pass

    try:
        create_session(
            db, "user-1",
            now=datetime(2026, 1, 1),
        )
        assert False, "Naive timestamps must be rejected."
    except ValueError:
        pass
    db.close()
