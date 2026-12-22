import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Chat RAG User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Chat RAG Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_chat_empty_workspace(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "chat_empty@example.com", "Empty Chat WS"
    )

    # Create conversation
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    # Send message to empty workspace
    chat_res = await client.post(
        "/api/v1/chat",
        json={"workspace_id": ws_id, "conversation_id": conv_id, "message": "What is RAGForge?"},
        headers=headers,
    )
    assert chat_res.status_code == 200
    data = chat_res.json()
    assert data["conversation_id"] == conv_id
    assert data["user_message"]["content"] == "What is RAGForge?"
    assert "No indexed documents are available" in data["assistant_message"]["content"]
    assert len(data["assistant_message"]["citations"]) == 0


@pytest.mark.asyncio
async def test_chat_end_to_end_and_citations(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "chat_e2e@example.com", "E2E Chat WS"
    )

    # 1. Upload & Ingest document
    doc_content = (
        b"RAGForge is an adaptive hybrid retrieval platform.\n\n"
        b"SentenceTransformers all-MiniLM-L6-v2 produces 384-dimensional dense vectors."
    )
    upload_res = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_id},
        files={"file": ("rag_overview.txt", doc_content, "text/plain")},
        headers=headers,
    )
    assert upload_res.status_code == 201

    # 2. Create conversation
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    # 3. Send first message
    msg1_res = await client.post(
        "/api/v1/chat",
        json={"workspace_id": ws_id, "conversation_id": conv_id, "message": "What embedding model does RAGForge use?"},
        headers=headers,
    )
    assert msg1_res.status_code == 200
    data1 = msg1_res.json()
    assert len(data1["assistant_message"]["content"]) > 0
    citations1 = data1["assistant_message"]["citations"]
    assert len(citations1) >= 1
    assert citations1[0]["document_name"] == "rag_overview.txt"

    # 4. Multi-turn follow-up question
    msg2_res = await client.post(
        "/api/v1/chat",
        json={"workspace_id": ws_id, "conversation_id": conv_id, "message": "What dimension vectors does it produce?"},
        headers=headers,
    )
    assert msg2_res.status_code == 200
    data2 = msg2_res.json()
    assert len(data2["assistant_message"]["content"]) > 0

    # 5. Verify conversation history retrieval
    history_res = await client.get(
        f"/api/v1/conversations/{conv_id}?workspace_id={ws_id}",
        headers=headers,
    )
    assert history_res.status_code == 200
    hist_data = history_res.json()
    # Should have 4 messages: User1, Asst1, User2, Asst2
    assert len(hist_data["messages"]) == 4
    # Check auto-title update
    assert "What embedding model" in hist_data["title"]


@pytest.mark.asyncio
async def test_chat_cross_workspace_attack_fails(client: AsyncClient):
    token_a, headers_a, ws_a_id = await create_user_and_workspace(
        client, "usera_chat@example.com", "Workspace A"
    )
    token_b, headers_b, ws_b_id = await create_user_and_workspace(
        client, "userb_chat@example.com", "Workspace B"
    )

    # User A creates conversation in Workspace A
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_a_id},
        headers=headers_a,
    )
    conv_a_id = conv_res.json()["id"]

    # User B attempts to chat in User A's conversation -> HTTP 404
    attack_res = await client.post(
        "/api/v1/chat",
        json={"workspace_id": ws_a_id, "conversation_id": conv_a_id, "message": "Unauthorized message"},
        headers=headers_b,
    )
    assert attack_res.status_code == 404
