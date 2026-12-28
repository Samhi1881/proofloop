from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.access_control import (
    ensure_schema,
    get_workspace_evidence_source,
    get_workspace_experiment,
    list_workspace_experiments,
)
from app.ownership_migration import migrate_workspace_ownership


def test_workspace_root_queries_never_return_another_workspaces_data(tmp_path):
    db = sqlite3.connect(tmp_path / "workspace-queries.db")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.executescript("""
        CREATE TABLE experiments (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE evidence_sources (
            id TEXT PRIMARY KEY, title TEXT NOT NULL
        );
    """)
    for user_id, email, workspace_id, workspace_name in (
        ("u1", "one@example.org", "w1", "Workspace one"),
        ("u2", "two@example.org", "w2", "Workspace two"),
    ):
        db.execute(
            "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
            (user_id, email, email, "now", "now"),
        )
        db.execute(
            "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
            (workspace_id, workspace_name, "now", "now"),
        )
        db.execute(
            "INSERT INTO workspace_memberships (id,workspace_id,user_id,role,created_at) VALUES (?,?,?,?,?)",
            ("m-" + user_id, workspace_id, user_id, "owner", "now"),
        )
    db.execute("INSERT INTO experiments VALUES ('exp-1','Private one','2026-01-01')")
    db.execute("INSERT INTO experiments VALUES ('exp-2','Private two','2026-01-02')")
    db.execute("INSERT INTO evidence_sources VALUES ('src-1','Source one')")
    db.execute("INSERT INTO evidence_sources VALUES ('src-2','Source two')")
    db.commit()

    migrate_workspace_ownership(db, "w1")
    db.execute("UPDATE experiments SET workspace_id='w2' WHERE id='exp-2'")
    db.execute("UPDATE evidence_sources SET workspace_id='w2' WHERE id='src-2'")
    db.commit()

    assert get_workspace_experiment(db, "u1", "w1", "exp-1")["id"] == "exp-1"
    assert get_workspace_experiment(db, "u1", "w1", "exp-2") is None
    assert get_workspace_evidence_source(db, "u1", "w1", "src-2") is None
    assert get_workspace_experiment(db, "u2", "w2", "exp-2")["id"] == "exp-2"
    assert [row["id"] for row in list_workspace_experiments(db, "u1", "w1")] == ["exp-1"]

    try:
        get_workspace_experiment(db, "u2", "w1", "exp-1")
        assert False, "A user without workspace membership must not query that workspace."
    except PermissionError:
        pass
    db.close()



def test_empty_role_allowlist_does_not_grant_default_access(tmp_path):
    db = sqlite3.connect(tmp_path / "empty-roles.db")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.executescript("""
        CREATE TABLE experiments (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE evidence_sources (id TEXT PRIMARY KEY, title TEXT NOT NULL);
    """)
    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u1", "one@example.org", "one@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w1", "Workspace", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspace_memberships (id,workspace_id,user_id,role,created_at) VALUES (?,?,?,?,?)",
        ("m1", "w1", "u1", "owner", "now"),
    )
    db.execute("INSERT INTO experiments VALUES ('exp-1','Private','now')")
    db.execute("INSERT INTO evidence_sources VALUES ('src-1','Source')")
    db.commit()
    migrate_workspace_ownership(db, "w1")

    try:
        get_workspace_experiment(db, "u1", "w1", "exp-1", allowed_roles=[])
        assert False, "An empty allowlist must never fall back to all roles."
    except ValueError:
        pass
    db.close()
