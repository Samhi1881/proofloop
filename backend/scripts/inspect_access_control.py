"""Read-only schema inventory for planning workspace-ownership migrations.

Usage: python scripts/inspect_access_control.py [database-path]
Only schema metadata and row counts are emitted; row contents are never printed.
"""
import json
import sqlite3
import sys
from pathlib import Path


OWNERSHIP_ROOTS = {"experiments", "evidence_sources"}
EXPECTED_RELATIONSHIPS = {
    "questions": "experiments",
    "model_runs": "experiments",
    "question_variants": "experiments",
    "evidence_passages": "evidence_sources",
    "claims": "model_runs",
    "claim_evidence": "claims",
    "verifications": "claims",
    "human_reviews": "verifications",
    "corrections": "model_runs",
    "retests": "corrections",
}


def inspect_database(database_path):
    path = Path(database_path)
    if not path.is_file():
        raise FileNotFoundError(f"Database does not exist: {path}")
    db = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        tables = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        table_names = {row["name"] for row in tables}
        inventory = []
        for table in sorted(table_names):
            quoted = '"' + table.replace('"', '""') + '"'
            columns = [dict(row) for row in db.execute(f"PRAGMA table_info({quoted})")]
            foreign_keys = [dict(row) for row in db.execute(f"PRAGMA foreign_key_list({quoted})")]
            count = db.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0]
            inventory.append({
                "table": table,
                "row_count": count,
                "columns": [column["name"] for column in columns],
                "foreign_keys": [
                    {"column": fk["from"], "references_table": fk["table"], "references_column": fk["to"]}
                    for fk in foreign_keys
                ],
                "has_workspace_id": any(column["name"] == "workspace_id" for column in columns),
            })

        gaps = []
        for child, parent in EXPECTED_RELATIONSHIPS.items():
            if child not in table_names:
                gaps.append(f"Expected table missing: {child}")
                continue
            child_info = next(item for item in inventory if item["table"] == child)
            if not any(fk["references_table"] == parent for fk in child_info["foreign_keys"]):
                gaps.append(f"{child} has no declared foreign key to {parent}")
        for root in sorted(OWNERSHIP_ROOTS & table_names):
            root_info = next(item for item in inventory if item["table"] == root)
            if not root_info["has_workspace_id"]:
                gaps.append(f"{root} has no workspace_id ownership column")
        return {
            "database": path.name,
            "read_only": True,
            "tables": inventory,
            "workspace_ownership_gaps": gaps,
            "safe_for_multi_tenant_use": not gaps and all(
                item["has_workspace_id"] for item in inventory
            ),
        }
    finally:
        db.close()


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "proofloop.db"
    print(json.dumps(inspect_database(target), indent=2))
