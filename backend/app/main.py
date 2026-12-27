from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Literal
from uuid import uuid4
from datetime import datetime, timezone

app = FastAPI(title="ProofLoop API", version="0.1.0", description="Evidence-grounded multilingual GenAI reliability experiments")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class ExperimentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    language_profile: str = Field(default="English", max_length=120)
    target_provider: str = Field(default="openai-compatible", max_length=80)
    target_model: str = Field(default="", max_length=160)
    question_count: int = Field(default=5, ge=5, le=100)
    repetitions: int = Field(default=3, ge=1, le=10)

experiments: dict[str, dict] = {}

@app.get("/health")
def health():
    return {"status": "ok", "service": "proofloop-api", "version": "0.1.0"}

@app.get("/api/v1/experiments")
def list_experiments():
    return {"items": list(experiments.values()), "count": len(experiments)}

@app.post("/api/v1/experiments", status_code=201)
def create_experiment(payload: ExperimentCreate):
    experiment_id = f"EXP-{uuid4().hex[:8].upper()}"
    record = {"id": experiment_id, **payload.model_dump(), "status": "CONFIGURED", "created_at": datetime.now(timezone.utc).isoformat(), "questions": [], "runs": []}
    experiments[experiment_id] = record
    return record

@app.get("/api/v1/experiments/{experiment_id}")
def get_experiment(experiment_id: str):
    if experiment_id not in experiments:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiments[experiment_id]
