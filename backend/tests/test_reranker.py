import pytest
from unittest.mock import MagicMock, patch
from app.rag.reranking.base import BaseReranker
from app.rag.reranking.cross_encoder import LocalCrossEncoderReranker, resolve_device
from app.rag.reranking.factory import get_reranker
from app.rag.reranking.noop import NoOpReranker
from app.rag.retrieval.types import RetrievedChunk
from fastapi import HTTPException


def test_noop_reranker():
    reranker = NoOpReranker()
    c1 = RetrievedChunk(chunk_id="1", document_id="d1", document_name="doc.txt", content="Chunk 1", score=0.8)
    c2 = RetrievedChunk(chunk_id="2", document_id="d1", document_name="doc.txt", content="Chunk 2", score=0.9)

    # Normal truncation
    res = reranker.rerank("query", [c1, c2], top_k=1)
    assert len(res) == 1
    assert res[0].chunk_id == "1"

    # Empty list / zero top_k
    assert reranker.rerank("query", [], top_k=5) == []
    assert reranker.rerank("query", [c1], top_k=0) == []


def test_reranker_factory():
    local_reranker = get_reranker("local")
    assert isinstance(local_reranker, LocalCrossEncoderReranker)

    noop_reranker = get_reranker("noop")
    assert isinstance(noop_reranker, NoOpReranker)

    with pytest.raises(HTTPException) as exc_info:
        get_reranker("unsupported_provider")
    assert exc_info.value.status_code == 400


def test_resolve_device():
    assert resolve_device("cpu") == "cpu"
    dev = resolve_device("auto")
    assert dev in ["mps", "cuda", "cpu"]


def test_local_cross_encoder_reranking_mocked():
    reranker = LocalCrossEncoderReranker(model_name="mock-model", device="cpu")

    c1 = RetrievedChunk(
        chunk_id="c1",
        document_id="d1",
        document_name="python.txt",
        content="Python is a programming language.",
        page_number=1,
        chunk_index=0,
        score=0.7,
        retrieval_strategy="hybrid",
        dense_rank=2,
        bm25_rank=1,
        rrf_score=0.032,
    )
    c2 = RetrievedChunk(
        chunk_id="c2",
        document_id="d1",
        document_name="python.txt",
        content="Cooking recipes for delicious pasta.",
        page_number=2,
        chunk_index=1,
        score=0.95,
        retrieval_strategy="hybrid",
        dense_rank=1,
        bm25_rank=5,
        rrf_score=0.030,
    )
    c3 = RetrievedChunk(
        chunk_id="c3",
        document_id="d2",
        document_name="java.txt",
        content="Java virtual machine runs bytecode.",
        page_number=1,
        chunk_index=0,
        score=0.6,
        retrieval_strategy="hybrid",
        dense_rank=3,
        bm25_rank=2,
        rrf_score=0.031,
    )

    chunks = [c1, c2, c3]

    # Mock sentence_transformers CrossEncoder predict
    mock_cross_encoder_cls = MagicMock()
    mock_model_instance = MagicMock()
    # Mock scores: c1 gets 8.5 (high), c2 gets -2.1 (low recipe), c3 gets 4.2 (medium)
    mock_model_instance.predict.return_value = [8.5, -2.1, 4.2]
    mock_cross_encoder_cls.return_value = mock_model_instance

    with patch.dict("sys.modules", {"sentence_transformers": MagicMock(CrossEncoder=mock_cross_encoder_cls)}):
        query = "Tell me about programming languages"
        reranked = reranker.rerank(query, chunks, top_k=2)

        # Check prediction was called with (query, chunk.text) pairs
        mock_model_instance.predict.assert_called_once_with([
            (query, c1.text),
            (query, c2.text),
            (query, c3.text),
        ])

        assert len(reranked) == 2

        # 1st reranked chunk should be c1 (score 8.5)
        assert reranked[0].chunk_id == "c1"
        assert reranked[0].rerank_score == 8.5
        assert reranked[0].rerank_rank == 1

        # 2nd reranked chunk should be c3 (score 4.2)
        assert reranked[1].chunk_id == "c3"
        assert reranked[1].rerank_score == 4.2
        assert reranked[1].rerank_rank == 2

        # Verify ALL original Phase 7 metadata is preserved!
        assert reranked[0].document_name == "python.txt"
        assert reranked[0].dense_rank == 2
        assert reranked[0].bm25_rank == 1
        assert reranked[0].rrf_score == 0.032
        assert reranked[0].retrieval_strategy == "hybrid"
