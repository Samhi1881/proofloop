import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_calibration.py"


class CalibrationEvaluationTests(unittest.TestCase):
    def test_temperature_fit_improves_overconfident_validation_scores(self):
        from importlib.util import spec_from_file_location, module_from_spec
        spec = spec_from_file_location("evaluate_calibration", SCRIPT)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        cases = [
            {"gold": 0, "probs": [0.7, 0.2, 0.1]},
            {"gold": 1, "probs": [0.2, 0.7, 0.1]},
            {"gold": 2, "probs": [0.1, 0.2, 0.7]},
            {"gold": 0, "probs": [0.6, 0.3, 0.1]},
            {"gold": 1, "probs": [0.3, 0.6, 0.1]},
            {"gold": 2, "probs": [0.2, 0.3, 0.5]},
        ]
        temperature = module.fit_temperature(cases)
        self.assertGreater(temperature, 0)
        self.assertLessEqual(module.metrics(cases, temperature)["negative_log_likelihood"],
                             module.metrics(cases, 1.0)["negative_log_likelihood"])

    def test_loader_rejects_probabilities_that_do_not_sum_to_one(self):
        from importlib.util import spec_from_file_location, module_from_spec
        spec = spec_from_file_location("evaluate_calibration", SCRIPT)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text(json.dumps({"cases": [{
                "gold_verdict": "SUPPORTED",
                "probabilities": {"SUPPORTED": 0.8, "CONTRADICTED": 0.8,
                                  "INSUFFICIENT_EVIDENCE": 0.1}
            }]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                module.load(path)


if __name__ == "__main__":
    unittest.main()
