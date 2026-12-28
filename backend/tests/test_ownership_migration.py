from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.access_control import ensure_schema
from app.ownership_migration import migrate_workspace_ownership


def make_database(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.executescript("""
        CREATE TABLE experiments (id TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE evidence_sources (id TEXT PRIMARY KEY, title TEXT NOT NULL);
        INSERT INTO experiments VALUES ('exp-1', 'Experiment one');
        INSERT INTO experiments VALUES ('exp-2', 'Experiment two');
        INSERT INTO evidence_sources VALUES ('src-1', 'Source one');
        INSERT INTO evidence_sources VALUES ('src-2', 'Source two');
    """)
    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u1", "owner@example.org", "owner@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w1", "Workspace one", "now", "now"),
    )
    db.commit()
    return db


def test_migration_adds_ownership_columns_and_assigns_existing_roots(tmp_path):
    db = make_database(tmp_path / "migration.db")

    result = migrate_workspace_ownership(db, "w1")

    assert result["all_rows_assigned"] is True
    assert result["endpoint_isolation_enabled"] is False
    assert result["roots"]["experiments"] == {
        "assigned_to_workspace": 2, "unassigned": 0
    }
    assert result["roots"]["evidence_sources"] == {
        "assigned_to_workspace": 2, "unassigned": 0
    }
    assert db.execute(
        "SELECT COUNT(*) FROM experiments WHERE workspace_id='w1'"
    ).fetchone()[0] == 2
    assert db.execute(
        "SELECT COUNT(*) FROM evidence_sources WHERE workspace_id='w1'"
    ).fetchone()[0] == 2
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    db.commit()
    db.close()


def test_migration_is_idempotent_and_preserves_existing_assignments(tmp_path):
    db = make_database(tmp_path / "idempotent.db")
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w2", "Workspace two", "now", "now"),
    )
    db.commit()

    migrate_workspace_ownership(db, "w1")
    db.execute("UPDATE experiments SET workspace_id='w2' WHERE id='exp-2'")
    db.commit()
    result = migrate_workspace_ownership(db, "w1")

    assert result["roots"]["experiments"]["assigned_to_workspace"] == 1
    assert result["roots"]["experiments"]["unassigned"] == 0
    assert db.execute(
        "SELECT workspace_id FROM experiments WHERE id='exp-2'"
    ).fetchone()[0] == "w2"
    db.close()


def test_migration_requires_an_explicit_active_workspace(tmp_path):
    db = make_database(tmp_path / "invalid-workspace.db")
    for workspace_id in ("", "missing"):
        try:
            migrate_workspace_ownership(db, workspace_id)
            assert False, "Migration must require a valid explicit workspace."
        except ValueError:
            pass

    db.execute("UPDATE workspaces SET status='SUSPENDED' WHERE id='w1'")
    db.commit()
    try:
        migrate_workspace_ownership(db, "w1")
        assert False, "Suspended workspaces must not receive ownership migration."
    except ValueError:
        pass

    columns = [row["name"] for row in db.execute("PRAGMA table_info(experiments)")]
    assert "workspace_id" not in columns
    db.close()


def test_migration_rolls_back_schema_changes_if_a_root_is_missing(tmp_path):
    db = sqlite3.connect(tmp_path / "rollback.db")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.execute("CREATE TABLE experiments (id TEXT PRIMARY KEY)")
    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u1", "owner@example.org", "owner@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w1", "Workspace one", "now", "now"),
    )
    db.commit()

    try:
        migrate_workspace_ownership(db, "w1")
        assert False, "Migration must fail when an ownership root is missing."
    except ValueError:
        pass

    columns = [row["name"] for row in db.execute("PRAGMA table_info(experiments)")]
    assert "workspace_id" not in columns
    db.close()
