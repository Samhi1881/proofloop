import os
import unittest
from unittest.mock import patch

from app import evidence_signals


class EvidenceSignalTests(unittest.IsolatedAsyncioTestCase):
    async def test_unconfigured_signal_is_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            result = await evidence_signals.score_evidence_pairs("Claim", [{"passage_id": "p1", "text": "Evidence"}])
        self.assertFalse(result["enabled"])
        self.assertEqual(result["items"], [])

    async def test_valid_labels_are_returned_for_known_passages_only(self):
        class FakeResponse:
            def raise_for_status(self): pass
            def json(self):
                import json
                return {"choices": [{"message": {"content": json.dumps({"results": [
                    {"passage_id": "p1", "label": "ENTAILMENT", "explanation": "Direct support"},
                    {"passage_id": "unknown", "label": "CONTRADICTION", "explanation": "Ignore"},
                    {"passage_id": "p2", "label": "NOT_A_LABEL", "explanation": "Ignore"}
                ]})}}]}
        class FakeClient:
            def __init__(self, timeout): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def post(self, *args, **kwargs): return FakeResponse()
        with patch.dict(os.environ, {
            "PROOFLOOP_NLI_BASE_URL": "https://nli.example/v1",
            "PROOFLOOP_NLI_API_KEY": "test-key",
            "PROOFLOOP_NLI_MODEL": "test-model"
        }), patch("app.evidence_signals.httpx.AsyncClient", FakeClient):
            result = await evidence_signals.score_evidence_pairs("Claim", [
                {"passage_id": "p1", "text": "Evidence"},
                {"passage_id": "p2", "text": "Other"}
            ])
        self.assertTrue(result["enabled"])
        self.assertEqual(result["items"], [{
            "passage_id": "p1", "label": "ENTAILMENT", "explanation": "Direct support"
        }])


if __name__ == "__main__":
    unittest.main()
