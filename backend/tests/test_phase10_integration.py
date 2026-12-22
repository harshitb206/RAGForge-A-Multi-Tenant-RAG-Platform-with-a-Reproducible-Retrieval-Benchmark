import pytest
from uuid import uuid4
from httpx import AsyncClient
from app.rag.retrieval.types import RetrievedChunk


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "P10 User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Phase 10 Test Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_phase10_rag_query_api_compression_and_verification_flags(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(client, "p10query@example.com", "P10 WS")

    # Upload document to workspace
    doc_res = await client.post(
        "/api/v1/documents",
        data={"workspace_id": str(ws_id)},
        files={"file": ("test.md", b"# BM25 & Dense RAG\nBM25 relies on term frequency. Dense RAG uses vector embeddings.", "text/markdown")},
        headers=headers,
    )
    assert doc_res.status_code == 201

    # Execute RAG query with compression=True and verification=True
    query_res = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id,
            "query": "How does BM25 compare to Dense RAG?",
            "top_k": 3,
            "retrieval_strategy": "hybrid",
            "reranking_enabled": True,
            "compression_enabled": True,
            "verification_enabled": True,
        },
        headers=headers,
    )
    assert query_res.status_code == 200
    data = query_res.json()

    assert "answer" in data
    assert "retrieval" in data
    assert data["retrieval"]["compression_enabled"] is True
    assert data["retrieval"]["verification_enabled"] is True
    assert "compression" in data["retrieval"]
    assert "verification" in data["retrieval"]


@pytest.mark.asyncio
async def test_phase10_chat_api_compression_and_verification_flags(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(client, "p10chat@example.com", "P10 Chat WS")

    # Upload document
    await client.post(
        "/api/v1/documents",
        data={"workspace_id": str(ws_id)},
        files={"file": ("notes.md", b"# RAGForge Subsystems\nRAGForge includes BM25, Cross-Encoder reranking, and adaptive routing.", "text/markdown")},
        headers=headers,
    )

    # Create conversation
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id, "title": "Phase 10 Chat"},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    # Send chat message with compression & verification ON
    chat_res = await client.post(
        "/api/v1/chat",
        json={
            "workspace_id": ws_id,
            "conversation_id": conv_id,
            "message": "What subsystems are included in RAGForge?",
            "retrieval_strategy": "adaptive",
            "compression_enabled": True,
            "verification_enabled": True,
        },
        headers=headers,
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    asst_msg = chat_data["assistant_message"]

    assert asst_msg["compression_enabled"] is True
    assert asst_msg["verification_enabled"] is True
    assert asst_msg["compression"] is not None
    assert asst_msg["verification"] is not None
