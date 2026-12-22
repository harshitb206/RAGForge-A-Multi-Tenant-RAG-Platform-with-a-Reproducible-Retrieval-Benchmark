import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Hybrid API User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Hybrid Search Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_search_endpoint_with_retrieval_strategies(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "hybrid_search@example.com", "Search WS"
    )

    for strategy in ["dense", "bm25", "hybrid"]:
        query_res = await client.post(
            "/api/v1/rag/query",
            json={
                "workspace_id": ws_id,
                "query": "What is hybrid retrieval and RRF fusion?",
                "top_k": 3,
                "retrieval_strategy": strategy,
            },
            headers=headers,
        )
        assert query_res.status_code == 200, query_res.text
        data = query_res.json()
        assert data["retrieval"]["retrieval_strategy"] == strategy
        assert data["retrieval_strategy"] == strategy
        assert "answer" in data
        assert "sources" in data


@pytest.mark.asyncio
async def test_chat_endpoint_with_retrieval_strategies(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "hybrid_chat@example.com", "Chat WS"
    )

    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id, "title": "Hybrid Strategy Chat"},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    for strategy in ["dense", "bm25", "hybrid"]:
        chat_res = await client.post(
            "/api/v1/chat",
            json={
                "workspace_id": ws_id,
                "conversation_id": conv_id,
                "message": f"Explain strategy {strategy}",
                "retrieval_strategy": strategy,
            },
            headers=headers,
        )
        assert chat_res.status_code == 200, chat_res.text
        data = chat_res.json()
        assert data["assistant_message"]["retrieval_strategy"] == strategy
        assert len(data["assistant_message"]["content"]) > 0
