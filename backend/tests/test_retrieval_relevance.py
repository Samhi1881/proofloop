import sqlite3
import unittest

from app.reliability import retrieve_bm25


class RetrievalRelevanceGuardTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE evidence_sources (
                id TEXT PRIMARY KEY, title TEXT, source_url TEXT, publisher TEXT,
                language TEXT, source_type TEXT
            );
            CREATE TABLE evidence_passages (
                id TEXT PRIMARY KEY, source_id TEXT, text TEXT, token_count INTEGER
            );
            INSERT INTO evidence_sources VALUES
                ('paris-source', 'ProofLoop Sarvam smoke-test reference', '', '',
                 'English', 'user_provided'),
                ('health-source', 'Hydration and respiratory illness', '', '',
                 'English', 'curated');
            INSERT INTO evidence_passages VALUES
                ('paris', 'paris-source',
                 'Paris is the capital of France. Paris is the largest city in France and is located on the River Seine.',
                 21),
                ('hydration', 'health-source',
                 'Drinking fluids supports hydration during illness. Staying hydrated can help the body function normally.',
                 15);
        """)

    def tearDown(self):
        self.db.close()

    def test_unrelated_paris_smoke_test_is_not_returned_for_health_claim(self):
        results = retrieve_bm25(
            self.db,
            "It can help with hydration, which is generally beneficial when you are sick.",
            5,
            "English",
        )
        self.assertNotIn("paris", [item["passage_id"] for item in results])

    def test_relevant_hydration_passage_is_returned(self):
        results = retrieve_bm25(
            self.db,
            "It can help with hydration, which is generally beneficial when you are sick.",
            5,
            "English",
        )
        self.assertIn("hydration", [item["passage_id"] for item in results])

    def test_unrelated_passage_is_not_returned_for_viral_infection_claim(self):
        results = retrieve_bm25(
            self.db,
            "Warm water does not cure a viral infection.",
            5,
            "English",
        )
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
