"""Optional multilingual hybrid retrieval adapters.

BM25 remains the deterministic fallback. Dense retrieval is enabled only when an
OpenAI-compatible embeddings endpoint is explicitly configured. Scores are
ranking signals, never probabilities of factual support.
"""
from __future__ import annotations

import math
import os
from typing import Any

import httpx

from . import reliability


def reciprocal_rank_fusion(rankings: list[list[dict[str, Any]]], k: int = 60) -> list[dict[str, Any]]:
    """Fuse ranked passage lists using RRF while retaining passage metadata."""
    if k < 1:
        raise ValueError("RRF k must be positive.")
    fused: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = {}
    for ranking in rankings:
        seen: set[str] = set()
        for rank, item in enumerate(ranking, start=1):
            passage_id = str(item.get("passage_id", ""))
            if not passage_id or passage_id in seen:
                continue
            seen.add(passage_id)
            scores[passage_id] = scores.get(passage_id, 0.0) + 1.0 / (k + rank)
            if passage_id not in fused:
                fused[passage_id] = dict(item)
    result = []
    for passage_id, item in fused.items():
        item["rrf_score"] = round(scores[passage_id], 8)
        result.append(item)
    result.sort(key=lambda item: item["rrf_score"], reverse=True)
    return result


def _normalise(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        return vector
    return [value / norm for value in vector]


async def _embed(texts: list[str]) -> list[list[float]]:
    base_url = os.getenv("PROOFLOOP_EMBEDDINGS_BASE_URL", "").strip().rstrip("/")
    api_key = os.getenv("PROOFLOOP_EMBEDDINGS_API_KEY", "").strip()
    model = os.getenv("PROOFLOOP_EMBEDDINGS_MODEL", "").strip()
    if not (base_url and api_key and model):
        return []
    timeout = float(os.getenv("PROOFLOOP_EMBEDDINGS_TIMEOUT_SECONDS", "20"))
    if timeout <= 0 or timeout > 120:
        raise ValueError("Embedding timeout must be between 0 and 120 seconds.")
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{base_url}/embeddings",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "input": texts},
        )
        response.raise_for_status()
        payload = response.json()
    data = payload.get("data", [])
    if not isinstance(data, list) or len(data) != len(texts):
        raise ValueError("Embedding provider returned an unexpected number of vectors.")
    # Provider response order is not guaranteed. Require a complete, unique
    # zero-based index set before aligning vectors with the input texts.
    indices = [item.get("index") if isinstance(item, dict) else None for item in data]
    if any(isinstance(index, bool) or not isinstance(index, int) for index in indices):
        raise ValueError("Embedding provider returned an invalid vector index.")
    if sorted(indices) != list(range(len(texts))):
        raise ValueError("Embedding provider returned missing or duplicate vector indices.")
    data.sort(key=lambda item: item["index"])
    vectors = []
    for item in data:
        vector = item.get("embedding")
        if not isinstance(vector, list) or not vector or any(
            isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            for value in vector
        ):
            raise ValueError("Embedding provider returned an invalid vector.")
        vectors.append(_normalise([float(value) for value in vector]))
    if len({len(vector) for vector in vectors}) != 1:
        raise ValueError("Embedding provider returned inconsistent vector dimensions.")
    return vectors



async def _rerank(query: str, items: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Call an explicitly configured Cohere-compatible /rerank endpoint."""
    base_url = os.getenv("PROOFLOOP_RERANK_BASE_URL", "").strip().rstrip("/")
    api_key = os.getenv("PROOFLOOP_RERANK_API_KEY", "").strip()
    model = os.getenv("PROOFLOOP_RERANK_MODEL", "").strip()
    if not (base_url and api_key and model):
        return items[:limit]
    timeout = float(os.getenv("PROOFLOOP_RERANK_TIMEOUT_SECONDS", "20"))
    if timeout <= 0 or timeout > 120:
        raise ValueError("Reranker timeout must be between 0 and 120 seconds.")
    candidates = items[:max(limit * 4, limit)]
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{base_url}/rerank",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "query": query,
                  "documents": [str(item.get("text", "")) for item in candidates],
                  "top_n": min(limit, len(candidates))},
        )
        response.raise_for_status()
        payload = response.json()
    results = payload.get("results", [])
    if not isinstance(results, list):
        raise ValueError("Reranker returned an invalid results array.")
    ranked = []
    seen = set()
    for result in results:
        if not isinstance(result, dict):
            continue
        index = result.get("index")
        score = result.get("relevance_score")
        if (isinstance(index, bool) or not isinstance(index, int) or
                index < 0 or index >= len(candidates) or index in seen or
                isinstance(score, bool) or not isinstance(score, (int, float)) or
                not math.isfinite(score)):
            continue
        seen.add(index)
        item = dict(candidates[index])
        item["rerank_score"] = float(score)
        ranked.append(item)
    if not ranked and candidates:
        raise ValueError("Reranker returned no valid ranked passages.")
    ranked.sort(key=lambda item: item["rerank_score"], reverse=True)
    return ranked[:limit]


async def retrieve_hybrid(db, query: str, limit: int = 5, language: str | None = None) -> dict[str, Any]:
    """BM25 + optional dense retrieval, fused with RRF.

    Provider failures degrade safely to BM25 and are surfaced in metadata. Dense
    retrieval is opt-in so installations without an embedding provider stay usable.
    """
    lexical = reliability.retrieve_bm25(db, query, max(limit * 4, limit), language)
    base = {"items": lexical[:limit], "retriever": "BM25 + character trigrams",
            "dense_enabled": False, "reranker": "not_configured", "warnings": []}
    if not (os.getenv("PROOFLOOP_EMBEDDINGS_BASE_URL") and
            os.getenv("PROOFLOOP_EMBEDDINGS_API_KEY") and
            os.getenv("PROOFLOOP_EMBEDDINGS_MODEL")):
        return base

    rows = db.execute("""SELECT p.id AS passage_id,p.text,p.token_count,
        s.id AS source_id,s.title,s.source_url,s.publisher,s.language,s.source_type
        FROM evidence_passages p JOIN evidence_sources s ON s.id=p.source_id""").fetchall()
    if not rows:
        return {**base, "retriever": "BM25 + character trigrams (empty dense corpus)"}
    try:
        vectors = await _embed([query] + [row["text"] for row in rows])
        query_vector = vectors[0]
        dense = []
        for row, vector in zip(rows, vectors[1:]):
            if len(vector) != len(query_vector):
                raise ValueError("Embedding provider returned inconsistent query/document dimensions.")
            item = dict(row)
            item["dense_score"] = sum(a * b for a, b in zip(query_vector, vector))
            dense.append(item)
        dense.sort(key=lambda item: item["dense_score"], reverse=True)
        dense = dense[:max(limit * 4, limit)]
        fused = reciprocal_rank_fusion([lexical, dense])
        for item in fused:
            item["score"] = item["rrf_score"]
        reranker_enabled = all(os.getenv(key, "").strip() for key in (
            "PROOFLOOP_RERANK_BASE_URL", "PROOFLOOP_RERANK_API_KEY", "PROOFLOOP_RERANK_MODEL"))
        if reranker_enabled:
            try:
                fused = await _rerank(query, fused, limit)
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                return {"items": fused[:limit], "retriever": "BM25 + dense embeddings + RRF",
                        "dense_enabled": True, "embedding_model": os.getenv("PROOFLOOP_EMBEDDINGS_MODEL"),
                        "reranker": "failed_fallback_to_rrf",
                        "warnings": [f"Reranker unavailable; RRF ordering retained ({type(exc).__name__})."]}
        return {"items": fused[:limit], "retriever": "BM25 + dense embeddings + RRF",
                "dense_enabled": True, "embedding_model": os.getenv("PROOFLOOP_EMBEDDINGS_MODEL"),
                "reranker": "cross_encoder_api" if reranker_enabled else "not_configured", "warnings": []}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        base["warnings"].append(f"Dense retrieval unavailable; BM25 fallback used ({type(exc).__name__}).")
        return base


def route_verification(*, evidence_count: int, top_score: float | None,
                       source_count: int, verifier_disagreement: bool = False) -> dict[str, str]:
    """Transparent first-stage policy; not a learned router."""
    if evidence_count == 0 or top_score is None:
        return {"action": "ABSTAIN_OR_EXPAND_RETRIEVAL", "reason": "No evidence candidate."}
    if verifier_disagreement or evidence_count < 2 or source_count < 2:
        return {"action": "ESCALATE_HUMAN_REVIEW", "reason": "Evidence is sparse or verifier signals disagree."}
    if top_score < 0.01:
        return {"action": "EXPAND_RETRIEVAL", "reason": "Weak retrieval signal."}
    return {"action": "STANDARD_HUMAN_REVIEW", "reason": "Evidence is available; human review remains required."}
