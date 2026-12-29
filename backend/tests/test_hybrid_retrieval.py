import os
import sqlite3
import unittest
from unittest.mock import patch

from app import advanced_retrieval


class HybridRetrievalTests(unittest.IsolatedAsyncioTestCase):
    async def test_dense_embeddings_are_fused_with_lexical_rankings(self):
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE evidence_sources (
                id TEXT, title TEXT, source_url TEXT, publisher TEXT,
                language TEXT, source_type TEXT
            );
            CREATE TABLE evidence_passages (
                id TEXT, source_id TEXT, text TEXT, token_count INTEGER
            );
            INSERT INTO evidence_sources VALUES
                ('s1','Lexical result','','','English','user_provided'),
                ('s2','Semantic result','','','Hindi','user_provided');
            INSERT INTO evidence_passages VALUES
                ('p1','s1','exact lexical passage',3),
                ('p2','s2','semantic meaning passage',3);
        """)
        lexical = [{"passage_id": "p1", "source_id": "s1", "title": "Lexical result", "score": 1.0}]
        async def fake_embed(texts):
            return [[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]]
        with patch.dict(os.environ, {
            "PROOFLOOP_EMBEDDINGS_BASE_URL": "https://embeddings.example/v1",
            "PROOFLOOP_EMBEDDINGS_API_KEY": "test-key",
            "PROOFLOOP_EMBEDDINGS_MODEL": "test-embedding"
        }), patch("app.advanced_retrieval.reliability.retrieve_bm25", return_value=lexical), patch(
            "app.advanced_retrieval._embed", side_effect=fake_embed
        ):
            result = await advanced_retrieval.retrieve_hybrid(db, "query", 2)
        self.assertTrue(result["dense_enabled"])
        self.assertEqual(result["retriever"], "BM25 + dense embeddings + RRF")
        self.assertEqual(result["items"][0]["passage_id"], "p1")
        self.assertEqual(result["items"][1]["passage_id"], "p2")
        self.assertEqual(result["items"][1]["dense_score"], 1.0)
        db.close()

    async def test_missing_embedding_configuration_uses_bm25(self):
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        with patch.dict(os.environ, {}, clear=True), patch(
            "app.advanced_retrieval.reliability.retrieve_bm25", return_value=[]
        ):
            result = await advanced_retrieval.retrieve_hybrid(db, "query")
        self.assertFalse(result["dense_enabled"])
        self.assertEqual(result["retriever"], "BM25 + character trigrams")
        db.close()


if __name__ == "__main__":
    unittest.main()
