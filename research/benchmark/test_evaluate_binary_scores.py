import unittest

from evaluate_binary_scores import evaluate


class BinaryScoreTests(unittest.TestCase):
    def test_ranking_metrics_and_threshold(self):
        rows = [
            {"gold_hallucinated": True, "score": 0.9},
            {"gold_hallucinated": True, "score": 0.8},
            {"gold_hallucinated": False, "score": 0.2},
            {"gold_hallucinated": False, "score": 0.1}
        ]
        result = evaluate(rows, 0.5)
        self.assertEqual(result["auroc"], 1.0)
        self.assertEqual(result["average_precision"], 1.0)
        self.assertEqual(result["f1"], 1.0)

    def test_requires_both_classes(self):
        with self.assertRaises(ValueError):
            evaluate([{"gold_hallucinated": True, "score": 0.9}])


if __name__ == "__main__":
    unittest.main()
