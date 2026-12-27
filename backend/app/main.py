import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DATABASE_PATH = Path(os.getenv("PROOFLOOP_DATABASE_PATH", "proofloop.db"))
app = FastAPI(title="ProofLoop API", version="0.1.0", description="Evidence-grounded multilingual GenAI reliability experiments")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("PROOFLOOP_CORS_ORIGINS", "http://localhost:3000").split(","), allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type", "Authorization"])

class ExperimentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    language_profile: str = Field(default="English", max_length=120)
    target_provider: str = Field(default="openai-compatible", max_length=80)
    target_model: str = Field(default="", max_length=160)
    question_count: int = Field(default=5, ge=5, le=100)
    repetitions: int = Field(default=3, ge=1, le=10)

@contextmanager
def connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    finally:
        db.close()

def initialize_database():
    with connection() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS experiments (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, language_profile TEXT NOT NULL,
            target_provider TEXT NOT NULL, target_model TEXT NOT NULL,
            question_count INTEGER NOT NULL, repetitions INTEGER NOT NULL,
            status TEXT NOT NULL, created_at TEXT NOT NULL
        )""")

def serialize(row: sqlite3.Row) -> dict:
    record = dict(row)
    record["questions"] = []
    record["runs"] = []
    return record

@app.on_event("startup")
def startup():
    initialize_database()

@app.get("/health")
def health():
    return {"status": "ok", "service": "proofloop-api", "version": "0.1.0"}

@app.get("/api/v1/experiments")
def list_experiments():
    with connection() as db:
        rows = db.execute("SELECT * FROM experiments ORDER BY created_at DESC").fetchall()
    return {"items": [serialize(row) for row in rows], "count": len(rows)}

@app.post("/api/v1/experiments", status_code=201)
def create_experiment(payload: ExperimentCreate):
    experiment_id = f"EXP-{uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    with connection() as db:
        db.execute("""INSERT INTO experiments
            (id, name, language_profile, target_provider, target_model, question_count, repetitions, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (experiment_id, payload.name, payload.language_profile, payload.target_provider,
             payload.target_model, payload.question_count, payload.repetitions, "CONFIGURED", created_at))
    return {"id": experiment_id, **payload.model_dump(), "status": "CONFIGURED", "created_at": created_at, "questions": [], "runs": []}

@app.get("/api/v1/experiments/{experiment_id}")
def get_experiment(experiment_id: str):
    with connection() as db:
        row = db.execute("SELECT * FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return serialize(row)
