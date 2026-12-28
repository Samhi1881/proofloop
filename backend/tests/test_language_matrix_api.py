import json
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app import main


def test_matrix_generation_and_human_review_are_persisted(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "proofloop-test.db")
    monkeypatch.setattr(main, "API_KEY", "test-key")
    monkeypatch.setattr(main, "DEFAULT_MODEL", "test-model")
    variants = [
        {"language_code": "hi-IN", "format": "native", "question_text": "भारत का संविधान कब लागू हुआ?", "equivalence_notes": "Preserved date question"},
        {"language_code": "hi-IN", "format": "romanized", "question_text": "Bharat ka Samvidhan kab lagu hua?", "equivalence_notes": "Romanized"},
    ]
    monkeypatch.setattr(main, "chat_completion", AsyncMock(return_value=(json.dumps({"variants": variants}), {})))

    with TestClient(main.app) as client:
        experiment = client.post("/api/v1/experiments", json={"name": "Matrix test", "question_count": 5, "repetitions": 1}).json()
        experiment_id = experiment["id"]
        with main.connection() as db:
            db.execute(
                """INSERT INTO questions
                (id, experiment_id, question_text, language_profile, challenge_type, difficulty,
                 expected_answer, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                ("Q-MATRIX-1", experiment_id, "When did the Constitution of India come into effect?",
                 "English", "temporal", "medium", "Evidence-backed date", "APPROVED", "2026-12-28T00:00:00Z"),
            )

        response = client.post(
            f"/api/v1/experiments/{experiment_id}/matrix",
            json={"question_id": "Q-MATRIX-1", "language_codes": ["hi-IN"], "formats": ["native", "romanized"]},
        )
        assert response.status_code == 201
        assert response.json()["count"] == 2
        first_variant = response.json()["items"][0]
        assert first_variant["semantic_equivalence_status"] == "PENDING_HUMAN_REVIEW"

        review = client.patch(
            f"/api/v1/experiments/{experiment_id}/matrix/{first_variant['id']}/review",
            json={"decision": "APPROVED", "reviewer_id": "reviewer-01", "reviewer_notes": "Meaning preserved"},
        )
        assert review.status_code == 200
        assert review.json()["reviewer_decision"] == "APPROVED"

        listing = client.get(f"/api/v1/experiments/{experiment_id}/matrix")
        assert listing.status_code == 200
        assert listing.json()["count"] == 2
        assert sum(item["reviewer_decision"] == "APPROVED" for item in listing.json()["items"]) == 1


def test_matrix_rejects_unknown_language_code(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "proofloop-invalid.db")
    with TestClient(main.app) as client:
        experiment = client.post("/api/v1/experiments", json={"name": "Invalid matrix"}).json()
        response = client.post(
            f"/api/v1/experiments/{experiment['id']}/matrix",
            json={"question_id": "Q-MISSING", "language_codes": ["xx-IN"], "formats": ["native"]},
        )
        assert response.status_code == 422
