"""Replay a stored Failure Card without calling a model.

Usage: python -m app.replay FC-XXXXXXXXXX
"""
import json
import os
import sqlite3
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m app.replay FC-<id>")
    card_id = sys.argv[1]
    database = Path(os.getenv("PROOFLOOP_DATABASE_PATH", "proofloop.db"))
    if not database.exists():
        raise SystemExit(f"Database not found: {database}")
    db = sqlite3.connect(database)
    db.row_factory = sqlite3.Row
    card = db.execute("SELECT * FROM failure_cards WHERE id=?", (card_id,)).fetchone()
    if card is None:
        db.close()
        raise SystemExit(f"Failure Card not found: {card_id}")
    run = db.execute("SELECT * FROM model_runs WHERE id=?", (card["run_id"],)).fetchone()
    claim = db.execute("SELECT * FROM claims WHERE id=?", (card["claim_id"],)).fetchone()
    verification = db.execute("SELECT * FROM verifications WHERE id=?", (card["verification_id"],)).fetchone()
    reviews = db.execute("SELECT * FROM human_reviews WHERE verification_id=? ORDER BY created_at", (card["verification_id"],)).fetchall()
    db.close()
    result = {
        "replay_type": "STORED_RECORD_REPLAY",
        "live_model_rerun": False,
        "failure_card": dict(card),
        "original_run": dict(run) if run else None,
        "claim": dict(claim) if claim else None,
        "verification": dict(verification) if verification else None,
        "human_reviews": [dict(item) for item in reviews],
        "note": "This reproduces persisted records only; it does not call a model or regenerate the original stochastic output."
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
