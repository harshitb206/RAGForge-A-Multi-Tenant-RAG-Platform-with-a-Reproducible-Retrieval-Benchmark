import pytest
from unittest.mock import AsyncMock, patch
from uuid import uuid4
from httpx import AsyncClient, Response
from app.models.document import DocumentStatus, FileType
from app.providers.llm.factory import get_llm_provider
from app.providers.llm.gemini import GeminiLLMProvider
from app.providers.llm.mock import MockLLMProvider
from app.providers.llm.openai import OpenAILLMProvider
from app.rag.context import ContextBuilder
from app.rag.retrieval import DenseRetriever
from app.schemas.rag import RAGQueryRequest
from app.services.chunker import ChunkData
from app.services.ingestion_service import IngestionService
from fastapi import HTTPException


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "RAG User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "RAG Test Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


def test_rag_query_request_validation():
    # Empty query validation
    with pytest.raises(ValueError):
        RAGQueryRequest(workspace_id=uuid4(), query="   ")

    # Valid request with defaults
    req = RAGQueryRequest(workspace_id=uuid4(), query="What is RAGForge?")
    assert req.query == "What is RAGForge?"
    assert req.top_k == 5


def test_provider_factory_selection_and_error():
    assert isinstance(get_llm_provider("mock"), MockLLMProvider)
    assert isinstance(get_llm_provider("openai"), OpenAILLMProvider)
    assert isinstance(get_llm_provider("gemini"), GeminiLLMProvider)

    with pytest.raises(HTTPException) as exc:
        get_llm_provider("invalid_provider")
    assert exc.value.status_code == 503
    assert "Unsupported LLM provider" in exc.value.detail


def test_context_builder_formatting_and_truncation():
    builder = ContextBuilder(max_chars=200)

    chunks = [
        {
            "document_name": "report.pdf",
            "page_number": 2,
            "chunk_index": 0,
            "content": "First chunk content paragraph.",
        },
        {
            "document_name": "report.pdf",
            "page_number": 3,
            "chunk_index": 1,
            "content": "Second chunk content paragraph with details.",
        },
    ]

    context = builder.build_context(chunks)
    assert "[Source 1]" in context
    assert "report.pdf" in context
    assert "First chunk content" in context


@pytest.mark.asyncio
async def test_llm_providers_behavior():
    # 1. Mock Provider
    mock_provider = MockLLMProvider()
    resp = await mock_provider.generate("CONTEXT:\n[Source 1]\nTesting mock.\n\nUSER QUESTION:\nWhat is this?")
    assert resp.provider == "mock"
    assert len(resp.content) > 0

    # 2. OpenAI without API key -> HTTP 503
    openai_provider = OpenAILLMProvider(api_key="")
    with pytest.raises(HTTPException) as excinfo_openai:
        await openai_provider.generate("Test prompt")
    assert excinfo_openai.value.status_code == 503

    # 3. Gemini without API key -> HTTP 503
    gemini_provider = GeminiLLMProvider(api_key="")
    with pytest.raises(HTTPException) as excinfo_gemini:
        await gemini_provider.generate("Test prompt")
    assert excinfo_gemini.value.status_code == 503


@pytest.mark.asyncio
async def test_mocked_openai_and_gemini_successful_generation():
    # Mock OpenAI API call
    openai_provider = OpenAILLMProvider(api_key="sk-test-key", model="gpt-4o-mini")
    mock_openai_response = Response(
        status_code=200,
        json={
            "choices": [{"message": {"content": "OpenAI generated answer."}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        },
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_openai_response
        res = await openai_provider.generate("Test query prompt")
        assert res.provider == "openai"
        assert res.model == "gpt-4o-mini"
        assert res.content == "OpenAI generated answer."
        assert res.token_usage["total_tokens"] == 15

    # Mock Gemini API call
    gemini_provider = GeminiLLMProvider(api_key="test-gemini-key", model="gemini-1.5-flash")
    mock_gemini_response = Response(
        status_code=200,
        json={
            "candidates": [{"content": {"parts": [{"text": "Gemini generated answer."}]}}],
            "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 6, "totalTokenCount": 18},
        },
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_gemini_response
        res = await gemini_provider.generate("Test query prompt")
        assert res.provider == "gemini"
        assert res.model == "gemini-1.5-flash"
        assert res.content == "Gemini generated answer."
        assert res.token_usage["total_tokens"] == 18


@pytest.mark.asyncio
async def test_rag_query_empty_workspace(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "empty_ws_user@example.com", "Empty WS"
    )

    res = await client.post(
        "/api/v1/rag/query",
        json={"workspace_id": ws_id, "query": "What is in this workspace?", "top_k": 5},
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert "No indexed documents are available" in data["answer"]
    assert len(data["sources"]) == 0
    assert data["retrieval"]["returned_chunks"] == 0


@pytest.mark.asyncio
async def test_rag_query_end_to_end_and_isolation(client: AsyncClient):
    token_a, headers_a, ws_a_id = await create_user_and_workspace(
        client, "raga_user@example.com", "RAG Workspace A"
    )
    token_b, headers_b, ws_b_id = await create_user_and_workspace(
        client, "ragb_user@example.com", "RAG Workspace B"
    )

    # 1. User A uploads & ingests document into Workspace A
    txt_content = (
        b"RAGForge is an adaptive hybrid retrieval platform.\n\n"
        b"Phase 5 introduces baseline dense vector search and LLM answer generation."
    )
    upload_res = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_a_id},
        files={"file": ("rag_overview.txt", txt_content, "text/plain")},
        headers=headers_a,
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    # 2. User A queries Workspace A -> Success
    query_res_a = await client.post(
        "/api/v1/rag/query",
        json={"workspace_id": ws_a_id, "query": "What does Phase 5 introduce?", "top_k": 5},
        headers=headers_a,
    )
    assert query_res_a.status_code == 200
    data_a = query_res_a.json()
    assert "answer" in data_a
    assert len(data_a["answer"]) > 0
    assert "retrieval" in data_a
    assert "generation" in data_a
    assert data_a["retrieval"]["retrieval_latency_ms"] >= 0
    assert data_a["generation"]["generation_latency_ms"] >= 0
    assert data_a["total_latency_ms"] >= 0

    # Verify sources metadata
    assert len(data_a["sources"]) >= 1
    assert data_a["sources"][0]["document_name"] == "rag_overview.txt"

    # 3. Workspace Isolation: User B attempts to query Workspace A -> HTTP 404 Forbidden
    query_res_b = await client.post(
        "/api/v1/rag/query",
        json={"workspace_id": ws_a_id, "query": "Hacked query attempt", "top_k": 5},
        headers=headers_b,
    )
    assert query_res_b.status_code == 404
