import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.create_experiment_manifest import build_manifest


class ExperimentManifestTests(unittest.TestCase):
    def test_manifest_hashes_inputs_and_excludes_secrets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dataset = root / "gold.jsonl"
            predictions = root / "predictions.jsonl"
            dataset.write_text('{"id":1}\\n', encoding="utf-8")
            predictions.write_text('{"id":1,"label":"SUPPORTS"}\\n', encoding="utf-8")
            args = SimpleNamespace(
                dataset=str(dataset), predictions=str(predictions),
                dataset_name="FEVER", dataset_version="shared_task_dev",
                split="dev", provider="sarvam", model="sarvam-105b",
                verifier_provider="openrouter", verifier_model="nemotron",
                prompt_version="v1", retrieval_method="bm25", top_k=5,
                seed=42, run_id="test-run", notes="unit test"
            )
            with patch("scripts.create_experiment_manifest.git_commit", return_value="abc123"):
                manifest = build_manifest(args)
            self.assertEqual(manifest["dataset"]["sha256"], hashlib.sha256(dataset.read_bytes()).hexdigest())
            self.assertEqual(manifest["software"]["git_commit"], "abc123")
            self.assertEqual(manifest["target"]["model"], "sarvam-105b")
            self.assertNotIn("api_key", json.dumps(manifest).casefold())

    def test_missing_input_is_rejected(self):
        args = SimpleNamespace(dataset="missing.jsonl", predictions="missing-pred.jsonl")
        with self.assertRaises(ValueError):
            build_manifest(args)


if __name__ == "__main__":
    unittest.main()
