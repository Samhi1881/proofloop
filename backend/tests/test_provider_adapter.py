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
