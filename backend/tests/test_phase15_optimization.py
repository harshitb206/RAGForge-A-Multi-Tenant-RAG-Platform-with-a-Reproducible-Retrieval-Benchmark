import pytest
from httpx import AsyncClient
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.rag.retrieval.bm25 import BM25Retriever, invalidate_bm25_cache, _BM25_INDEX_CACHE
from app.schemas.rag import RAGQueryResponse, RetrievalMetrics, GenerationMetrics


@pytest.mark.asyncio
async def test_db_pool_configuration():
    """Verify Phase 15 connection pool settings exist with defaults."""
    assert hasattr(settings, "DB_POOL_SIZE")
    assert hasattr(settings, "DB_MAX_OVERFLOW")
    assert hasattr(settings, "DB_POOL_TIMEOUT")
    assert hasattr(settings, "DB_POOL_RECYCLE")
    assert hasattr(settings, "DB_POOL_PRE_PING")
    assert settings.DB_POOL_SIZE == 20
    assert settings.DB_MAX_OVERFLOW == 10


@pytest.mark.asyncio
async def test_performance_trace_schema():
    """Verify RAGQueryResponse schema contains optional performance_trace dictionary."""
    resp = RAGQueryResponse(
        answer="Test answer",
        sources=[],
        retrieval=RetrievalMetrics(
            top_k=5,
            returned_chunks=0,
            retrieval_latency_ms=12.5,
            retrieval_strategy="hybrid",
            reranking_enabled=False,
            rerank_latency_ms=0.0,
            query_analysis_latency_ms=1.2,
        ),
        generation=GenerationMetrics(
            provider="mock",
            model="mock",
            generation_latency_ms=45.0,
        ),
        total_latency_ms=58.7,
        performance_trace={
            "query_processing_ms": 1.2,
            "dense_retrieval_ms": 10.0,
            "bm25_ms": 2.5,
            "total_ms": 58.7,
        },
    )
    assert resp.performance_trace is not None
    assert "query_processing_ms" in resp.performance_trace
    assert resp.performance_trace["total_ms"] == 58.7


@pytest.mark.asyncio
async def test_bm25_index_caching_and_invalidation(db_session: AsyncSession):
    """Verify BM25 retriever caches workspace index and invalidation purges cache."""
    workspace_id = uuid4()
    retriever = BM25Retriever()

    # Initial retrieval on empty DB populates/attempts cache
    res1 = await retriever.retrieve(workspace_id=workspace_id, query="test query", db_session=db_session)
    assert res1 == []

    # Invalidate specific workspace
    invalidate_bm25_cache(workspace_id)
    assert str(workspace_id) not in _BM25_INDEX_CACHE

    # Invalidate all
    invalidate_bm25_cache(None)
    assert len(_BM25_INDEX_CACHE) == 0


async def create_test_auth(client: AsyncClient, email: str = "p15_test@example.com"):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "P15 User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": "P15 WS", "description": "P15 Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return headers, ws_id


@pytest.mark.asyncio
async def test_readiness_health_endpoint(client: AsyncClient):
    """Verify GET /health/ready returns active database and redis connection status."""
    response = await client.get("/health/ready")
    assert response.status_code in [200, 530, 503]
    data = response.json()
    assert "status" in data
    assert "database" in data
    assert "redis" in data


@pytest.mark.asyncio
async def test_document_list_pagination(client: AsyncClient):
    """Verify list_documents endpoint supports skip and limit parameters."""
    headers, ws_id = await create_test_auth(client, "doc_p15@example.com")
    response = await client.get(f"/api/v1/documents?workspace_id={ws_id}&skip=0&limit=2", headers=headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_conversation_list_pagination(client: AsyncClient):
    """Verify list_conversations endpoint supports skip and limit parameters."""
    headers, ws_id = await create_test_auth(client, "conv_p15@example.com")
    response = await client.get(f"/api/v1/conversations?workspace_id={ws_id}&skip=0&limit=2", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "conversations" in data
    assert "total" in data
