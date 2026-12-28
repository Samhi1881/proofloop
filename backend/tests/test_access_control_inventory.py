from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.inspect_access_control import inspect_database


def test_inventory_reports_unowned_roots_without_exposing_rows(tmp_path):
    database = tmp_path / "inventory.db"
    db = sqlite3.connect(database)
    db.executescript("""
        CREATE TABLE experiments (id TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE evidence_sources (id TEXT PRIMARY KEY, title TEXT NOT NULL);
        INSERT INTO experiments VALUES ('secret-id', 'private experiment name');
        INSERT INTO evidence_sources VALUES ('secret-source', 'private source title');
    """)
    db.close()

    result = inspect_database(database)

    assert result["read_only"] is True
    assert result["safe_for_multi_tenant_use"] is False
    assert "experiments has no workspace_id ownership column" in result["workspace_ownership_gaps"]
    assert "evidence_sources has no workspace_id ownership column" in result["workspace_ownership_gaps"]
    serialized = str(result)
    assert "private experiment name" not in serialized
    assert "private source title" not in serialized
    assert "secret-id" not in serialized


def test_inventory_uses_read_only_connection(tmp_path):
    database = tmp_path / "readonly.db"
    db = sqlite3.connect(database)
    db.execute("CREATE TABLE experiments (id TEXT PRIMARY KEY)")
    db.commit()
    db.close()

    result = inspect_database(database)

    assert result["read_only"] is True
    with sqlite3.connect(database) as check:
        assert check.execute("SELECT COUNT(*) FROM experiments").fetchone()[0] == 0



def test_inventory_rejects_unassigned_rows_and_missing_workspace_foreign_key(tmp_path):
    database = tmp_path / "ownership-gaps.db"
    db = sqlite3.connect(database)
    db.executescript("""
        CREATE TABLE workspaces (id TEXT PRIMARY KEY);
        CREATE TABLE experiments (
            id TEXT PRIMARY KEY,
            workspace_id TEXT
        );
        CREATE TABLE evidence_sources (
            id TEXT PRIMARY KEY,
            workspace_id TEXT REFERENCES workspaces(id)
        );
        INSERT INTO workspaces VALUES ('w1');
        INSERT INTO experiments VALUES ('exp-1', NULL);
        INSERT INTO evidence_sources VALUES ('src-1', 'w1');
    """)
    db.close()

    result = inspect_database(database)
    assert result["safe_for_multi_tenant_use"] is False
    assert "experiments has 1 rows without workspace ownership" in result["workspace_ownership_gaps"]
    assert "experiments.workspace_id has no foreign key to workspaces.id" in result["workspace_ownership_gaps"]
