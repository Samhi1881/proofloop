from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app import main


def test_health_and_experiment_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "proofloop-test.db")
    with TestClient(main.app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        created = client.post("/api/v1/experiments", json={"name": "Five-question pilot", "language_profile": "English", "question_count": 5, "repetitions": 3})
        assert created.status_code == 201
        experiment_id = created.json()["id"]
        assert created.json()["status"] == "CONFIGURED"
        listed = client.get("/api/v1/experiments")
        assert listed.status_code == 200
        assert listed.json()["count"] == 1
        assert listed.json()["items"][0]["id"] == experiment_id
        fetched = client.get(f"/api/v1/experiments/{experiment_id}")
        assert fetched.status_code == 200
        assert fetched.json()["name"] == "Five-question pilot"


def test_experiment_validation():
    with TestClient(main.app) as client:
        response = client.post("/api/v1/experiments", json={"name": "x"})
        assert response.status_code == 422
