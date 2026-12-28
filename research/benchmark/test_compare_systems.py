import unittest

from compare_systems import bootstrapAccuracyDifference, evaluate, retrievalMetrics


class CompareSystemsTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"example_id": "a", "gold_verdict": "SUPPORTED", "adjudicated": True,
             "language_pair": "en-hi", "relevant_passage_ids": ["p1"],
             "predictions": {
                 "proofloop": {"verdict": "SUPPORTED", "latency_ms": 10, "cost_usd": 0.01, "retrieved_passage_ids": ["p1", "p2"]},
                 "baseline": {"verdict": "CONTRADICTED", "latency_ms": 20, "cost_usd": 0.02, "retrieved_passage_ids": ["p2"]}
             }},
            {"example_id": "b", "gold_verdict": "CONTRADICTED", "adjudicated": True,
             "language_pair": "en-ta", "relevant_passage_ids": ["p3"],
             "predictions": {
                 "proofloop": {"verdict": "CONTRADICTED", "retrieved_passage_ids": ["p3"]},
                 "baseline": {"verdict": "CONTRADICTED", "retrieved_passage_ids": ["p3"]}
             }},
            {"example_id": "c", "gold_verdict": "SUPPORTED", "adjudicated": False,
             "predictions": {"proofloop": {"verdict": "SUPPORTED"}, "baseline": {"verdict": "SUPPORTED"}}}
        ]

    def test_shared_metrics_and_unadjudicated_exclusion(self):
        result = evaluate(self.rows, 100)
        self.assertEqual(result["scored_n"], 2)
        self.assertEqual(result["excluded_unadjudicated_n"], 1)
        self.assertEqual(result["systems"]["proofloop"]["accuracy"], 1.0)
        self.assertEqual(result["systems"]["baseline"]["accuracy"], 0.5)
        self.assertIn("baseline", result["proofloop_accuracy_difference_vs_baselines"])

    def test_retrieval_metrics(self):
        metrics = retrievalMetrics(self.rows[0], "proofloop", 5)
        self.assertEqual(metrics["recall"], 1.0)
        self.assertEqual(metrics["mrr"], 1.0)
        self.assertEqual(metrics["ndcg"], 1.0)

    def test_bootstrap_is_reproducible(self):
        first = bootstrapAccuracyDifference(self.rows[:2], "proofloop", "baseline", 100, 7)
        second = bootstrapAccuracyDifference(self.rows[:2], "proofloop", "baseline", 100, 7)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
