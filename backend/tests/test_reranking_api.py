import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Rerank API User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Rerank Test Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_search_endpoint_with_reranking(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "rerank_search@example.com", "Rerank Search WS"
    )

    # 1. Test search with reranking enabled
    query_res = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id,
            "query": "How does second stage cross-encoder reranking work?",
            "top_k": 3,
            "retrieval_strategy": "hybrid",
            "reranking_enabled": True,
        },
        headers=headers,
    )
    assert query_res.status_code == 200, query_res.text
    data = query_res.json()

    assert data["reranking_enabled"] is True
    assert "reranking_latency_ms" in data
    assert data["retrieval"]["reranking_enabled"] is True
    assert "answer" in data
    assert "sources" in data

    # 2. Test search with reranking disabled explicitly
    disabled_res = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id,
            "query": "How does second stage cross-encoder reranking work?",
            "top_k": 3,
            "retrieval_strategy": "dense",
            "reranking_enabled": False,
        },
        headers=headers,
    )
    assert disabled_res.status_code == 200, disabled_res.text
    disabled_data = disabled_res.json()
    assert disabled_data["reranking_enabled"] is False
    assert disabled_data["reranking_latency_ms"] == 0.0


@pytest.mark.asyncio
async def test_chat_endpoint_with_reranking(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "rerank_chat@example.com", "Rerank Chat WS"
    )

    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id, "title": "Reranking Chat Conversation"},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    chat_res = await client.post(
        "/api/v1/chat",
        json={
            "workspace_id": ws_id,
            "conversation_id": conv_id,
            "message": "Explain candidate retrieval vs cross-encoder reranking",
            "retrieval_strategy": "hybrid",
            "reranking_enabled": True,
        },
        headers=headers,
    )
    assert chat_res.status_code == 200, chat_res.text
    data = chat_res.json()
    assert data["assistant_message"]["reranking_enabled"] is True
    assert "reranking_latency_ms" in data["assistant_message"]
