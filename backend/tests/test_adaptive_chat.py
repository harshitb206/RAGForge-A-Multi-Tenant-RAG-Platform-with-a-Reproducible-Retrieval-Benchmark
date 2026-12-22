import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Adaptive Chat User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Adaptive Chat WS"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_chat_endpoint_with_adaptive_routing(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "adaptive_chat@example.com", "Adaptive Chat WS"
    )

    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id, "title": "Adaptive Chat Conversation"},
        headers=headers,
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    # 1. Send chat message with adaptive strategy
    chat_res = await client.post(
        "/api/v1/chat",
        json={
            "workspace_id": ws_id,
            "conversation_id": conv_id,
            "message": "BM25 vs semantic embeddings",
            "retrieval_strategy": "adaptive",
        },
        headers=headers,
    )
    assert chat_res.status_code == 200, chat_res.text
    data = chat_res.json()
    asst_msg = data["assistant_message"]

    assert asst_msg["adaptive_enabled"] is True
    assert asst_msg["adaptive"] is not None
    assert asst_msg["adaptive"]["query_type"] == "hybrid"
    assert asst_msg["adaptive"]["selected_strategy"] == "hybrid"
    assert asst_msg["query_analysis_latency_ms"] is not None

    # 2. Send follow-up ambiguous query
    chat_res_2 = await client.post(
        "/api/v1/chat",
        json={
            "workspace_id": ws_id,
            "conversation_id": conv_id,
            "message": "How does it work?",
            "adaptive_enabled": True,
        },
        headers=headers,
    )
    assert chat_res_2.status_code == 200, chat_res_2.text
    data_2 = chat_res_2.json()
    asst_msg_2 = data_2["assistant_message"]

    assert asst_msg_2["adaptive_enabled"] is True
    assert asst_msg_2["adaptive"]["query_type"] == "ambiguous"
    assert asst_msg_2["adaptive"]["candidate_top_k"] == 20
