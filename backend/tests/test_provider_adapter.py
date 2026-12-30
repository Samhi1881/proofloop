from pathlib import Path
import sys

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import main


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeAsyncClient:
    def __init__(self, *, timeout):
        self.timeout = timeout
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def post(self, url, *, headers, json):
        self.calls.append({"url": url, "headers": headers, "json": json})
        return FakeResponse(200, {
            "choices": [{"message": {"role": "assistant", "content": "A real-shaped provider response."}}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 8},
        })


@pytest.mark.anyio
async def test_sarvam_chat_completion_uses_v2_chat_completions(monkeypatch):
    client = FakeAsyncClient(timeout=None)
    monkeypatch.setattr(main.httpx, "AsyncClient", lambda **kwargs: client)

    text, usage = await main.chat_completion(
        [{"role": "user", "content": "Test question"}],
        "sarvam-105b",
        0.0,
        api_key="test-sarvam-key",
        base_url="https://api.sarvam.ai/v2",
        api_mode="chat_completions",
    )

    assert text == "A real-shaped provider response."
    assert usage == {"prompt_tokens": 12, "completion_tokens": 8}
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["url"] == "https://api.sarvam.ai/v2/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer test-sarvam-key"
    assert call["json"]["model"] == "sarvam-105b"
    assert call["json"]["messages"] == [{"role": "user", "content": "Test question"}]


def test_sarvam_configuration_is_reported_and_persisted(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "sarvam-provider-test.db")
    monkeypatch.setattr(main, "API_KEY", "test-sarvam-key")
    monkeypatch.setattr(main, "DEFAULT_MODEL", "sarvam-105b")
    monkeypatch.setattr(main, "API_MODE", "chat_completions")
    monkeypatch.setattr(main, "IS_SARVAM", True)

    with TestClient(main.app) as client:
        status = client.get("/api/v1/providers/status")
        assert status.status_code == 200
        assert status.json()["provider"] == "sarvam"
        assert status.json()["api_mode"] == "chat_completions"
        assert status.json()["configured"] is True

        created = client.post("/api/v1/experiments", json={"name": "Sarvam provider metadata"})
        assert created.status_code == 201
        assert created.json()["target_provider"] == "sarvam"
        assert created.json()["target_model"] == "sarvam-105b"

        with main.connection() as db:
            row = db.execute("SELECT target_provider, target_model FROM experiments WHERE id = ?", (created.json()["id"],)).fetchone()
        assert row["target_provider"] == "sarvam"
        assert row["target_model"] == "sarvam-105b"


def test_openai_compatible_provider_remains_supported(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "openai-provider-test.db")
    monkeypatch.setattr(main, "API_KEY", "test-openai-key")
    monkeypatch.setattr(main, "DEFAULT_MODEL", "test-openai-model")
    monkeypatch.setattr(main, "IS_SARVAM", False)

    with TestClient(main.app) as client:
        created = client.post("/api/v1/experiments", json={"name": "OpenAI-compatible metadata"})
        assert created.status_code == 201
        assert created.json()["target_provider"] == "openai-compatible"
        assert created.json()["target_model"] == "test-openai-model"



def test_quick_check_persists_target_response_and_evidence_verification(tmp_path, monkeypatch):
    from app import pipeline_api

    monkeypatch.setattr(main, "DATABASE_PATH", tmp_path / "quick-check-e2e.db")
    monkeypatch.setattr(main, "API_KEY", "test-provider-key")
    monkeypatch.setattr(main, "DEFAULT_MODEL", "sarvam-105b")
    monkeypatch.setattr(main, "IS_SARVAM", True)
    # This test covers same-model fallback; isolate it from local verifier credentials.
    monkeypatch.delenv("PROOFLOOP_VERIFIER_API_KEY", raising=False)
    monkeypatch.delenv("PROOFLOOP_VERIFIER_BASE_URL", raising=False)
    monkeypatch.delenv("PROOFLOOP_VERIFIER_MODEL", raising=False)
    passage_id = None
    calls = []

    async def fake_completion(messages, model, temperature=0.2, **kwargs):
        nonlocal passage_id
        calls.append({"model": model, "messages": messages})
        system_text = messages[0]["content"]
        if "Extract at most 8" in messages[-1]["content"]:
            return ('{"claims":[{"claim_text":"The capital of France is Paris.",'
                    '"source_quote":"The capital of France is Paris.",'
                    '"language":"English","entities":["France","Paris"],"confidence":0.99}]}'), {}
        if "Evidence-constrained verifier" in system_text:
            assert passage_id is not None
            return ('{"verdict":"SUPPORTED","rationale":"The cited passage directly states that Paris is the capital of France.",'
                    '"confidence":0.98,"evidence_ids":["' + passage_id + '"]}'), {}
        return "The capital of France is Paris.", {"prompt_tokens": 10, "completion_tokens": 7}

    monkeypatch.setattr(pipeline_api, "chat_completion", fake_completion)

    with TestClient(main.app) as client:
        evidence = client.post("/api/v1/evidence", json={
            "title": "France official facts",
            "publisher": "Test reference",
            "language": "English",
            "text": "The capital of France is Paris. Paris is the seat of the French government."
        })
        assert evidence.status_code == 201
        with main.connection() as db:
            passage = db.execute("SELECT id FROM evidence_passages LIMIT 1").fetchone()
            passage_id = passage["id"]

        checked = client.post("/api/v1/checks", json={
            "question": "What is the capital of France?",
            "language": "English"
        })
        assert checked.status_code == 201, checked.text
        payload = checked.json()
        assert payload["answer"] == "The capital of France is Paris."
        assert payload["claim_count"] == 1
        assert payload["claims"][0]["verdict"] == "SUPPORTED"
        assert payload["claims"][0]["evidence"][0]["passage_id"] == passage_id
        assert payload["verifier_independence"] == "SAME_MODEL_AS_TARGET"
        assert len(calls) == 3

        with main.connection() as db:
            saved_run = db.execute("SELECT provider, model, response, status FROM model_runs WHERE id = ?", (payload["run_id"],)).fetchone()
            saved_claim = db.execute("SELECT claim_text FROM claims WHERE run_id = ?", (payload["run_id"],)).fetchone()
            saved_verification = db.execute("SELECT verdict, evidence_ids_json FROM verifications WHERE id = ?", (payload["claims"][0]["verification_id"],)).fetchone()
        assert saved_run["provider"] == "sarvam"
        assert saved_run["model"] == "sarvam-105b"
        assert saved_run["response"] == payload["answer"]
        assert saved_run["status"] == "SUCCEEDED"
        assert saved_claim["claim_text"] == "The capital of France is Paris."
        assert saved_verification["verdict"] == "SUPPORTED"
        assert passage_id in saved_verification["evidence_ids_json"]
