import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Adaptive API User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Adaptive Test Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_search_endpoint_with_adaptive_routing(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "adaptive_search@example.com", "Adaptive Search WS"
    )

    # 1. Search with retrieval_strategy: "adaptive"
    query_res = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id,
            "query": "BM25Okapi parameters",
            "retrieval_strategy": "adaptive",
        },
        headers=headers,
    )
    assert query_res.status_code == 200, query_res.text
    data = query_res.json()

    assert data["adaptive_enabled"] is True
    assert data["adaptive"] is not None
    assert data["adaptive"]["query_type"] == "keyword"
    assert data["adaptive"]["selected_strategy"] == "bm25"
    assert "query_analysis_latency_ms" in data
    assert "answer" in data

    # 2. Search with adaptive_enabled: true
    query_res_2 = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id,
            "query": "How does semantic search work?",
            "adaptive_enabled": True,
        },
        headers=headers,
    )
    assert query_res_2.status_code == 200, query_res_2.text
    data_2 = query_res_2.json()

    assert data_2["adaptive_enabled"] is True
    assert data_2["adaptive"]["query_type"] == "semantic"
    assert data_2["adaptive"]["selected_strategy"] == "dense"

    # 3. Search with adaptive_enabled: false (explicit strategy preserved)
    query_res_3 = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id,
            "query": "BM25Okapi parameters",
            "retrieval_strategy": "dense",
            "adaptive_enabled": False,
        },
        headers=headers,
    )
    assert query_res_3.status_code == 200, query_res_3.text
    data_3 = query_res_3.json()

    assert data_3["adaptive_enabled"] is False
    assert data_3["adaptive"] is None
    assert data_3["retrieval_strategy"] == "dense"
