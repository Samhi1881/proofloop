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


    async def test_cross_encoder_reranks_candidates_by_relevance(self):
        class FakeResponse:
            def raise_for_status(self): pass
            def json(self):
                return {"results": [
                    {"index": 1, "relevance_score": 0.95},
                    {"index": 0, "relevance_score": 0.12}
                ]}
        class FakeClient:
            def __init__(self, timeout): self.timeout = timeout
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def post(self, *args, **kwargs): return FakeResponse()
        items = [
            {"passage_id": "lexical", "text": "lexical candidate"},
            {"passage_id": "semantic", "text": "semantic candidate"}
        ]
        with patch.dict(os.environ, {
            "PROOFLOOP_RERANK_BASE_URL": "https://rerank.example/v1",
            "PROOFLOOP_RERANK_API_KEY": "test-key",
            "PROOFLOOP_RERANK_MODEL": "test-reranker"
        }), patch("app.advanced_retrieval.httpx.AsyncClient", FakeClient):
            ranked = await advanced_retrieval._rerank("query", items, 2)
        self.assertEqual([item["passage_id"] for item in ranked], ["semantic", "lexical"])
        self.assertEqual(ranked[0]["rerank_score"], 0.95)

    async def test_cross_encoder_rejects_out_of_range_indices(self):
        class FakeResponse:
            def raise_for_status(self): pass
            def json(self):
                return {"results": [{"index": 99, "relevance_score": 0.9}]}
        class FakeClient:
            def __init__(self, timeout): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def post(self, *args, **kwargs): return FakeResponse()
        with patch.dict(os.environ, {
            "PROOFLOOP_RERANK_BASE_URL": "https://rerank.example/v1",
            "PROOFLOOP_RERANK_API_KEY": "test-key",
            "PROOFLOOP_RERANK_MODEL": "test-reranker"
        }), patch("app.advanced_retrieval.httpx.AsyncClient", FakeClient):
            with self.assertRaises(ValueError):
                await advanced_retrieval._rerank("query", [{"passage_id": "a", "text": "A"}], 1)

    async def test_embedding_response_requires_complete_unique_indices(self):
        class FakeResponse:
            def raise_for_status(self): pass
            def json(self):
                return {"data": [
                    {"index": 0, "embedding": [1.0, 0.0]},
                    {"index": 0, "embedding": [0.0, 1.0]}
                ]}
        class FakeClient:
            def __init__(self, timeout): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def post(self, *args, **kwargs): return FakeResponse()
        with patch.dict(os.environ, {
            "PROOFLOOP_EMBEDDINGS_BASE_URL": "https://embeddings.example/v1",
            "PROOFLOOP_EMBEDDINGS_API_KEY": "test-key",
            "PROOFLOOP_EMBEDDINGS_MODEL": "test-model"
        }), patch("app.advanced_retrieval.httpx.AsyncClient", FakeClient):
            with self.assertRaisesRegex(ValueError, "missing or duplicate"):
                await advanced_retrieval._embed(["first", "second"])

    async def test_embedding_response_is_sorted_by_validated_index(self):
        class FakeResponse:
            def raise_for_status(self): pass
            def json(self):
                return {"data": [
                    {"index": 1, "embedding": [0.0, 2.0]},
                    {"index": 0, "embedding": [3.0, 0.0]}
                ]}
        class FakeClient:
            def __init__(self, timeout): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
            async def post(self, *args, **kwargs): return FakeResponse()
        with patch.dict(os.environ, {
            "PROOFLOOP_EMBEDDINGS_BASE_URL": "https://embeddings.example/v1",
            "PROOFLOOP_EMBEDDINGS_API_KEY": "test-key",
            "PROOFLOOP_EMBEDDINGS_MODEL": "test-model"
        }), patch("app.advanced_retrieval.httpx.AsyncClient", FakeClient):
            vectors = await advanced_retrieval._embed(["first", "second"])
        self.assertEqual(vectors[0], [1.0, 0.0])
        self.assertEqual(vectors[1], [0.0, 1.0])


if __name__ == "__main__":
    unittest.main()
