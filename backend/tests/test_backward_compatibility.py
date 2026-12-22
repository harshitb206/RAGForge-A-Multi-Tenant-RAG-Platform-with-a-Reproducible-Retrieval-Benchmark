import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Compat User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Compat Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_backward_compatibility_dense_search(client: AsyncClient):
    _, headers, ws_id = await create_user_and_workspace(
        client, "compat_search@example.com", "Compat Search WS"
    )

    # Standard Phase 5/7 query without adaptive specified
    res = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id,
            "query": "What is dense vector retrieval?",
            "retrieval_strategy": "dense",
            "top_k": 3,
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()

    assert data["retrieval_strategy"] == "dense"
    assert data["adaptive_enabled"] is False
    assert data["adaptive"] is None
    assert data["query_analysis_latency_ms"] == 0.0
