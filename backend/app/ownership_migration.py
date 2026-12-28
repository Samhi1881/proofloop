"""Explicit, reversible-by-backup workspace ownership migration primitives.

This module only adds nullable ownership keys to the two data roots and assigns
currently-unowned rows to an operator-selected active workspace. It does not
claim endpoint isolation; that must be implemented separately.
"""
import sqlite3


OWNERSHIP_ROOTS = ("experiments", "evidence_sources")


def migrate_workspace_ownership(db: sqlite3.Connection, workspace_id: str):
    """Add root ownership columns and backfill NULL rows into an explicit workspace.

    Existing non-NULL assignments are preserved. The caller must back up the
    database before running this migration and must commit the surrounding
    transaction after reviewing the returned counts.
    """
    if not isinstance(workspace_id, str) or not workspace_id.strip():
        raise ValueError("An explicit workspace ID is required.")
    workspace_id = workspace_id.strip()
    workspace = db.execute(
        "SELECT id, status FROM workspaces WHERE id = ?", (workspace_id,)
    ).fetchone()
    if workspace is None or workspace["status"] != "ACTIVE":
        raise ValueError("The target workspace must exist and be active.")

    for table in OWNERSHIP_ROOTS:
        exists = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
        ).fetchone()
        if exists is None:
            raise ValueError(f"Required ownership root table is missing: {table}")

    db.execute("SAVEPOINT workspace_ownership_migration")
    try:
        for table in OWNERSHIP_ROOTS:
            columns = {
                row["name"] for row in db.execute(f"PRAGMA table_info({table})").fetchall()
            }
            if "workspace_id" not in columns:
                db.execute(
                    f"ALTER TABLE {table} ADD COLUMN workspace_id TEXT REFERENCES workspaces(id)"
                )
            db.execute(
                f"CREATE INDEX IF NOT EXISTS idx_{table}_workspace ON {table}(workspace_id)"
            )
            db.execute(
                f"UPDATE {table} SET workspace_id=? WHERE workspace_id IS NULL",
                (workspace_id,),
            )

        counts = {}
        for table in OWNERSHIP_ROOTS:
            counts[table] = {
                "assigned_to_workspace": db.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE workspace_id=?", (workspace_id,)
                ).fetchone()[0],
                "unassigned": db.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE workspace_id IS NULL"
                ).fetchone()[0],
            }
        db.execute("RELEASE SAVEPOINT workspace_ownership_migration")
        return {
            "workspace_id": workspace_id,
            "roots": counts,
            "all_rows_assigned": all(item["unassigned"] == 0 for item in counts.values()),
            "endpoint_isolation_enabled": False,
        }
    except Exception:
        db.execute("ROLLBACK TO SAVEPOINT workspace_ownership_migration")
        db.execute("RELEASE SAVEPOINT workspace_ownership_migration")
        raise
