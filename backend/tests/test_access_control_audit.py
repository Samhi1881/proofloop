import json
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.access_control import ensure_schema, record_audit_event


def test_audit_writer_records_bounded_structured_event(tmp_path):
    db = sqlite3.connect(tmp_path / "audit-writer.db")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u1", "actor@example.org", "actor@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w1", "Workspace", "now", "now"),
    )
    event_id = record_audit_event(
        db,
        "EVIDENCE_CREATED",
        actor_user_id="u1",
        workspace_id="w1",
        resource_type="evidence_source",
        resource_id="source-1",
        metadata={"source_type": "public_url", "review_required": True, "count": 2},
        now=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    row = db.execute("SELECT * FROM audit_events WHERE id=?", (event_id,)).fetchone()
    assert row["event_type"] == "EVIDENCE_CREATED"
    assert row["actor_user_id"] == "u1"
    assert row["workspace_id"] == "w1"
    assert json.loads(row["metadata_json"]) == {
        "count": 2, "review_required": True, "source_type": "public_url"
    }
    assert row["created_at"].startswith("2026-01-01T00:00:00")
    db.close()


def test_audit_writer_rejects_secrets_and_invalid_metadata(tmp_path):
    db = sqlite3.connect(tmp_path / "audit-validation.db")
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)

    invalid_cases = [
        ("SESSION_CREATED", {"session_token": "bearer"}),
        ("SESSION_CREATED", {"nested": {"api_key": "provider-secret"}}),
        ("SESSION_CREATED", {"csrf-token": "csrf-secret"}),
        ("SESSION_CREATED", ["not", "an", "object"]),
        ("SESSION_CREATED", {"large": "x" * 17_000}),
        ("session-created", {}),
        ("SESSION_CREATED", {"not_finite": float("nan")}),
    ]
    for event_type, metadata in invalid_cases:
        try:
            record_audit_event(db, event_type, metadata=metadata)
            assert False, "Invalid or sensitive audit metadata must be rejected."
        except ValueError:
            pass

    assert db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 0
    db.close()


def test_audit_writer_remains_append_only(tmp_path):
    db = sqlite3.connect(tmp_path / "audit-immutable.db")
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    event_id = record_audit_event(db, "SESSION_REVOKED")
    db.commit()

    for statement in (
        "UPDATE audit_events SET event_type='SESSION_CREATED' WHERE id=?",
        "DELETE FROM audit_events WHERE id=?",
    ):
        try:
            db.execute(statement, (event_id,))
            assert False, "Audit records must remain immutable."
        except sqlite3.IntegrityError:
            pass
    db.close()
