from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.access_control import (
    ensure_schema,
    get_workspace_membership,
    require_workspace_role,
)


def test_membership_role_checks_use_database_state(tmp_path):
    db = sqlite3.connect(tmp_path / "roles.db")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u-viewer", "viewer@example.org", "viewer@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w-one", "Workspace one", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspace_memberships (id,workspace_id,user_id,role,created_at) VALUES (?,?,?,?,?)",
        ("m-one", "w-one", "u-viewer", "viewer", "now"),
    )
    db.commit()

    membership = require_workspace_role(db, "u-viewer", "w-one", {"viewer", "reviewer"})
    assert membership["role"] == "viewer"

    try:
        require_workspace_role(db, "u-viewer", "w-one", {"owner", "admin"})
        assert False, "Viewer must not satisfy owner/admin authorization."
    except PermissionError:
        pass

    assert get_workspace_membership(db, "u-viewer", "unknown-workspace") is None
    db.execute("UPDATE workspace_memberships SET status='REVOKED' WHERE id='m-one'")
    db.commit()
    assert get_workspace_membership(db, "u-viewer", "w-one") is None

    try:
        require_workspace_role(db, "u-viewer", "w-one", {"viewer"})
        assert False, "Revoked membership must not authorize access."
    except PermissionError:
        pass

    try:
        require_workspace_role(db, "u-viewer", "w-one", {"superuser"})
        assert False, "Unknown roles must not be accepted."
    except ValueError:
        pass
    db.close()



def test_disabled_user_or_workspace_cannot_authorize_membership(tmp_path):
    db = sqlite3.connect(tmp_path / "inactive-membership.db")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    ensure_schema(db)
    db.execute(
        "INSERT INTO users (id,email,email_normalized,created_at,updated_at) VALUES (?,?,?,?,?)",
        ("u1", "user@example.org", "user@example.org", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspaces (id,name,created_at,updated_at) VALUES (?,?,?,?)",
        ("w1", "Workspace", "now", "now"),
    )
    db.execute(
        "INSERT INTO workspace_memberships (id,workspace_id,user_id,role,created_at) VALUES (?,?,?,?,?)",
        ("m1", "w1", "u1", "admin", "now"),
    )
    db.commit()

    db.execute("UPDATE workspaces SET status='SUSPENDED' WHERE id='w1'")
    db.commit()
    assert get_workspace_membership(db, "u1", "w1") is None

    db.execute("UPDATE workspaces SET status='ACTIVE' WHERE id='w1'")
    db.execute("UPDATE users SET status='DISABLED' WHERE id='u1'")
    db.commit()
    assert get_workspace_membership(db, "u1", "w1") is None
    db.close()
