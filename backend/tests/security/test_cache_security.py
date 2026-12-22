import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.cache_service import CacheService
from app.core.config import settings


@pytest.mark.asyncio
async def test_cache_workspace_isolation(db_session: AsyncSession, monkeypatch):
    """Verifies that query cache hits are strictly isolated per workspace."""
    monkeypatch.setattr(settings, "SEMANTIC_CACHE_ENABLED", True)

    cache_svc = CacheService(db_session)
    ws_id_a = uuid.uuid4()
    ws_id_b = uuid.uuid4()
    query = "What is the capital of France?"
    response_payload = {"answer": "Paris is the capital of France."}

    # Store cache entry for Workspace A
    await cache_svc.put(
        query=query,
        response_json=response_payload,
        workspace_id=ws_id_a,
    )

    # Cache lookup for Workspace A -> HIT
    hit_a = await cache_svc.get(query=query, workspace_id=ws_id_a)
    assert hit_a is not None
    assert hit_a[0]["answer"] == "Paris is the capital of France."

    # Cache lookup for Workspace B -> MISS (Strict Isolation)
    hit_b = await cache_svc.get(query=query, workspace_id=ws_id_b)
    assert hit_b is None
