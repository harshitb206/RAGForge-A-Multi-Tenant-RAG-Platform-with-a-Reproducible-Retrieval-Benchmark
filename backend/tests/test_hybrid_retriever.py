import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from app.rag.retrieval.factory import get_retriever
from app.rag.retrieval.hybrid import HybridRetriever
from app.rag.retrieval.dense import DenseRetriever
from app.rag.retrieval.bm25 import BM25Retriever
from app.rag.retrieval.fusion import ReciprocalRankFusion
from app.rag.retrieval.types import RetrievedChunk, RetrievalStrategy


def test_retriever_factory():
    dense = get_retriever("dense")
    assert isinstance(dense, DenseRetriever)

    bm25 = get_retriever("bm25")
    assert isinstance(bm25, BM25Retriever)

    hybrid = get_retriever("hybrid")
    assert isinstance(hybrid, HybridRetriever)

    with pytest.raises(HTTPException) as exc_info:
        get_retriever("invalid_strategy")
    assert exc_info.value.status_code == 400


@pytest.mark.asyncio
async def test_hybrid_retriever_execution():
    ws_id = uuid4()
    mock_db = AsyncMock()

    chunk1 = RetrievedChunk(
        chunk_id="c1",
        document_id="d1",
        document_name="doc.txt",
        content="Dense match chunk",
        chunk_index=0,
        score=0.95,
        dense_rank=1,
    )
    chunk2 = RetrievedChunk(
        chunk_id="c2",
        document_id="d1",
        document_name="doc.txt",
        content="BM25 match chunk",
        chunk_index=1,
        score=2.5,
        bm25_rank=1,
    )

    hybrid = HybridRetriever(rrf_fusion=ReciprocalRankFusion(k=60))

    with patch.object(
        hybrid.dense_retriever, "retrieve", new_callable=AsyncMock
    ) as mock_dense_retrieve, patch.object(
        hybrid.bm25_retriever, "retrieve", new_callable=AsyncMock
    ) as mock_bm25_retrieve:

        mock_dense_retrieve.return_value = [chunk1]
        mock_bm25_retrieve.return_value = [chunk2]

        fused = await hybrid.retrieve(
            workspace_id=ws_id,
            query="test query",
            top_k=5,
            db_session=mock_db,
        )

        mock_dense_retrieve.assert_awaited_once()
        mock_bm25_retrieve.assert_awaited_once()

        assert len(fused) == 2
        # chunk1 has dense_rank 1, chunk2 has bm25_rank 1
        assert fused[0].chunk_id in ["c1", "c2"]
        assert fused[1].chunk_id in ["c1", "c2"]
