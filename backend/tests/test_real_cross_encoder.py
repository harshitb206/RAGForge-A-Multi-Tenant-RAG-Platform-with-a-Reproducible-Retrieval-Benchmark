import pytest
from app.rag.reranking.cross_encoder import LocalCrossEncoderReranker
from app.rag.retrieval.types import RetrievedChunk


@pytest.mark.manual
def test_real_cross_encoder_reranking():
    """Manual integration test verifying real cross-encoder/ms-marco-MiniLM-L-6-v2 model inference."""
    reranker = LocalCrossEncoderReranker(
        model_name="cross-encoder/ms-marco-MiniLM-L-6-v2",
        device="auto",
    )

    query = "What embedding dimension does SentenceTransformers all-MiniLM-L6-v2 produce?"

    chunk1 = RetrievedChunk(
        chunk_id="c1",
        document_id="doc1",
        document_name="deep_learning.pdf",
        content="Deep learning models use multi-layer neural networks for representation learning.",
        page_number=1,
        chunk_index=0,
        score=0.9,
    )
    chunk2 = RetrievedChunk(
        chunk_id="c2",
        document_id="doc2",
        document_name="embeddings.txt",
        content="SentenceTransformers all-MiniLM-L6-v2 produces 384-dimensional dense vector embeddings.",
        page_number=3,
        chunk_index=2,
        score=0.7,
    )
    chunk3 = RetrievedChunk(
        chunk_id="c3",
        document_id="doc3",
        document_name="recipes.txt",
        content="Ingredients for sourdough bread: flour, water, salt, and active starter culture.",
        page_number=1,
        chunk_index=0,
        score=0.4,
    )

    candidates = [chunk1, chunk2, chunk3]

    # Execute reranking
    reranked = reranker.rerank(query=query, chunks=candidates, top_k=2)

    assert len(reranked) == 2
    # The exact matching document chunk2 MUST be ranked 1st by the real cross-encoder!
    assert reranked[0].chunk_id == "c2"
    assert reranked[0].rerank_rank == 1
    assert reranked[0].rerank_score is not None
    assert reranked[0].rerank_score > reranked[1].rerank_score
