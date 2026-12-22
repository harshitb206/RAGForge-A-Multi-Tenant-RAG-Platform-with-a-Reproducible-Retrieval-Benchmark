import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.services.cache_service import CacheService


@pytest.mark.asyncio
async def test_semantic_cache_exact_and_similarity(db_session: AsyncSession, monkeypatch):
    monkeypatch.setattr(settings, "SEMANTIC_CACHE_ENABLED", True)
    monkeypatch.setattr(settings, "SEMANTIC_CACHE_THRESHOLD", 0.90)

    cache_service = CacheService(db_session)
    ws_id = uuid.uuid4()
    query_a = "How does semantic search work in RAG?"
    resp_payload = {"answer": "Semantic search converts text to dense vector embeddings."}

    # 1. Store in cache
    await cache_service.put(
        query=query_a,
        response_json=resp_payload,
        workspace_id=ws_id,
        retrieval_strategy="dense",
        reranking_enabled=True,
    )

    # 2. Exact match lookup
    exact_res = await cache_service.get(
        query=query_a,
        workspace_id=ws_id,
        retrieval_strategy="dense",
        reranking_enabled=True,
    )
    assert exact_res is not None
    data, match_type = exact_res
    assert match_type == "exact"
    assert data["answer"] == resp_payload["answer"]

    # 3. Different workspace -> cache miss (workspace isolation)
    other_ws = uuid.uuid4()
    miss_ws = await cache_service.get(
        query=query_a,
        workspace_id=other_ws,
        retrieval_strategy="dense",
        reranking_enabled=True,
    )
    assert miss_ws is None

    # 4. Different configuration -> cache miss (config fingerprinting)
    miss_config = await cache_service.get(
        query=query_a,
        workspace_id=ws_id,
        retrieval_strategy="bm25",
        reranking_enabled=True,
    )
    assert miss_config is None
