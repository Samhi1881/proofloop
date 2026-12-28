import unittest

from evaluate import evaluate


class BenchmarkEvaluatorTests(unittest.TestCase):
    def test_confusion_metrics_and_unadjudicated_exclusion(self):
        rows = [
            {"gold_verdict": "SUPPORTED", "predicted_verdict": "SUPPORTED", "adjudicated": True, "language_pair": "English"},
            {"gold_verdict": "CONTRADICTED", "predicted_verdict": "SUPPORTED", "adjudicated": True, "language_pair": "English"},
            {"gold_verdict": "CONTRADICTED", "predicted_verdict": "CONTRADICTED", "adjudicated": False, "language_pair": "English"}
        ]
        result = evaluate(rows)
        self.assertEqual(result["scored_count"], 2)
        self.assertEqual(result["excluded_unadjudicated_count"], 1)
        self.assertEqual(result["accuracy"], 0.5)
        self.assertEqual(result["confusion_matrix"]["CONTRADICTED"]["SUPPORTED"], 1)

    def test_retrieval_recall_is_reported_by_language(self):
        rows = [
            {"gold_verdict": "SUPPORTED", "predicted_verdict": "SUPPORTED", "adjudicated": True,
             "language_pair": "English-mixed", "relevant_source_ids": ["S1"], "retrieved_source_ids": ["S2", "S1"]},
            {"gold_verdict": "SUPPORTED", "predicted_verdict": "SUPPORTED", "adjudicated": True,
             "language_pair": "English-mixed", "relevant_source_ids": ["S3"], "retrieved_source_ids": ["S4"]}
        ]
        result = evaluate(rows)
        self.assertEqual(result["retrieval_recall_at_k"]["English-mixed"], 0.5)

    def test_invalid_label_fails_closed(self):
        with self.assertRaises(ValueError):
            evaluate([{"gold_verdict": "MAYBE", "predicted_verdict": "SUPPORTED"}])


if __name__ == "__main__":
    unittest.main()
