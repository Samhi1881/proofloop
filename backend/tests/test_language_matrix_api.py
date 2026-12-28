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


def test_language_review_rejects_generic_reviewer_and_empty_rationale(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "proofloop-review-validation.db")
    monkeypatch.setattr(main, "API_KEY", "test-key")
    monkeypatch.setattr(main, "DEFAULT_MODEL", "test-model")
    variants = [
        {"language_code": "hi-IN", "format": "native", "question_text": "भारत का संविधान कब लागू हुआ?", "equivalence_notes": "Preserved date question"},
    ]
    monkeypatch.setattr(main, "chat_completion", AsyncMock(return_value=(json.dumps({"variants": variants}), {})))

    with TestClient(main.app) as client:
        experiment = client.post("/api/v1/experiments", json={"name": "Review validation"}).json()
        experiment_id = experiment["id"]
        with main.connection() as db:
            db.execute(
                """INSERT INTO questions
                (id, experiment_id, question_text, language_profile, challenge_type, difficulty,
                 expected_answer, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                ("Q-VALIDATE-1", experiment_id, "When did the Constitution of India come into effect?",
                 "English", "temporal", "medium", "Evidence-backed date", "APPROVED", "2026-12-28T00:00:00Z"),
            )
        created = client.post(
            f"/api/v1/experiments/{experiment_id}/matrix",
            json={"question_id": "Q-VALIDATE-1", "language_codes": ["hi-IN"], "formats": ["native"]},
        )
        assert created.status_code == 201
        variant_id = created.json()["items"][0]["id"]
        endpoint = f"/api/v1/experiments/{experiment_id}/matrix/{variant_id}/review"

        generic = client.patch(endpoint, json={
            "decision": "APPROVED", "reviewer_id": "language-reviewer",
            "reviewer_notes": "Meaning is preserved in this translation.",
        })
        assert generic.status_code == 422

        empty_rationale = client.patch(endpoint, json={
            "decision": "APPROVED", "reviewer_id": "reviewer-02", "reviewer_notes": "",
        })
        assert empty_rationale.status_code == 422

        short_rationale = client.patch(endpoint, json={
            "decision": "APPROVED", "reviewer_id": "reviewer-02", "reviewer_notes": "Looks good",
        })
        assert short_rationale.status_code == 422

        valid = client.patch(endpoint, json={
            "decision": "APPROVED", "reviewer_id": "reviewer-02",
            "reviewer_notes": "The entities and temporal meaning are preserved.",
        })
        assert valid.status_code == 200
        assert valid.json()["reviewer_id"] == "reviewer-02"
        assert valid.json()["reviewer_notes"] == "The entities and temporal meaning are preserved."


def test_wrong_translation_requires_nonblank_correction(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "proofloop-correction-validation.db")
    with TestClient(main.app) as client:
        experiment = client.post("/api/v1/experiments", json={"name": "Correction validation"}).json()
        experiment_id = experiment["id"]
        with main.connection() as db:
            db.execute(
                """INSERT INTO questions
                (id, experiment_id, question_text, language_profile, challenge_type, difficulty,
                 expected_answer, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                ("Q-SOURCE-1", experiment_id, "What does this sentence mean?", "English",
                 "translation", "medium", "A faithful translation", "APPROVED", "2026-12-28T00:00:00Z"),
            )
            db.execute(
                """INSERT INTO question_variants
                (id, experiment_id, source_question_id, language_name, language_code, writing_format,
                 question_text, semantic_equivalence_status, reviewer_decision, reviewer_id,
                 reviewer_notes, corrected_text, created_at, reviewed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                ("VAR-CORRECT-1", experiment_id, "Q-SOURCE-1", "Hindi", "hi-IN", "native",
                 "गलत अनुवाद", "PENDING_HUMAN_REVIEW", None, None, None, None, "2026-12-28T00:00:00Z", None),
            )
        endpoint = f"/api/v1/experiments/{experiment_id}/matrix/VAR-CORRECT-1/review"
        missing_correction = client.patch(endpoint, json={
            "decision": "WRONG_TRANSLATION", "reviewer_id": "reviewer-03",
            "reviewer_notes": "The negation is missing from the generated text.",
        })
        assert missing_correction.status_code == 422
        response = client.patch(endpoint, json={
            "decision": "WRONG_TRANSLATION", "reviewer_id": "reviewer-03",
            "reviewer_notes": "The negation is missing from the generated text.",
            "corrected_text": "   ",
        })
        assert response.status_code == 422
