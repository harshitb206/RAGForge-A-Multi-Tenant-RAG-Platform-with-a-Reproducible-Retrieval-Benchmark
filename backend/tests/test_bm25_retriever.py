import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock
from app.rag.retrieval.bm25 import BM25Retriever
from app.models.document_chunk import DocumentChunk
from app.models.document import Document, DocumentStatus, FileType


@pytest.mark.asyncio
async def test_bm25_retriever_keyword_matching():
    ws_id = uuid4()
    doc_id = uuid4()

    doc = Document(
        id=doc_id,
        workspace_id=ws_id,
        filename="ai_overview.pdf",
        file_type=FileType.PDF,
        status=DocumentStatus.COMPLETED,
    )

    chunk1 = DocumentChunk(
        id=uuid4(),
        document_id=doc_id,
        workspace_id=ws_id,
        chunk_index=0,
        content="Retrieval augmented generation enhances LLM performance using vector databases.",
        token_count=10,
        page_number=1,
    )
    chunk1.document = doc

    chunk2 = DocumentChunk(
        id=uuid4(),
        document_id=doc_id,
        workspace_id=ws_id,
        chunk_index=1,
        content="Quantum computing relies on qubits and superposition phenomena.",
        token_count=10,
        page_number=2,
    )
    chunk2.document = doc

    # Mock AsyncSession
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.all.return_value = [(chunk1, "ai_overview.pdf"), (chunk2, "ai_overview.pdf")]
    mock_db.execute.return_value = mock_result

    retriever = BM25Retriever()
    results = await retriever.retrieve(
        workspace_id=ws_id,
        query="Retrieval augmented generation vector",
        top_k=5,
        db_session=mock_db,
    )

    assert len(results) == 1
    assert results[0].chunk_id == str(chunk1.id)
    assert results[0].document_name == "ai_overview.pdf"
    assert results[0].bm25_rank == 1
    assert results[0].score >= 0.0


@pytest.mark.asyncio
async def test_bm25_retriever_empty_workspace():
    ws_id = uuid4()

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.all.return_value = []
    mock_db.execute.return_value = mock_result

    retriever = BM25Retriever()
    results = await retriever.retrieve(
        workspace_id=ws_id,
        query="anything",
        top_k=5,
        db_session=mock_db,
    )

    assert results == []
