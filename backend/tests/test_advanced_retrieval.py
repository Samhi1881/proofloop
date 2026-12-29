import unittest
from app.advanced_retrieval import reciprocal_rank_fusion, route_verification


class AdvancedRetrievalTests(unittest.TestCase):
    def test_rrf_combines_rankings_without_duplicate_passages(self):
        lexical = [{"passage_id": "a", "title": "A"}, {"passage_id": "b", "title": "B"}]
        dense = [{"passage_id": "b", "title": "B"}, {"passage_id": "c", "title": "C"}]
        fused = reciprocal_rank_fusion([lexical, dense])
        self.assertEqual([item["passage_id"] for item in fused], ["b", "a", "c"])
        self.assertEqual(len({item["passage_id"] for item in fused}), 3)

    def test_rrf_rejects_invalid_constant(self):
        with self.assertRaises(ValueError):
            reciprocal_rank_fusion([], 0)

    def test_router_abstains_without_evidence(self):
        self.assertEqual(route_verification(evidence_count=0, top_score=None, source_count=0)["action"],
                         "ABSTAIN_OR_EXPAND_RETRIEVAL")

    def test_router_escalates_sparse_evidence(self):
        self.assertEqual(route_verification(evidence_count=1, top_score=0.4, source_count=1)["action"],
                         "ESCALATE_HUMAN_REVIEW")


if __name__ == "__main__":
    unittest.main()
