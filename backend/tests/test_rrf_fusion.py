import pytest
from app.rag.retrieval.types import RetrievedChunk
from app.rag.retrieval.fusion import ReciprocalRankFusion


def test_rrf_fusion_empty_inputs():
    fusion = ReciprocalRankFusion(k=60)
    results = fusion.fuse([], [])
    assert results == []


def test_rrf_fusion_formula_and_ranks():
    fusion = ReciprocalRankFusion(k=60)

    chunk_a = RetrievedChunk(
        chunk_id="chunk_a",
        document_id="doc_1",
        document_name="doc1.pdf",
        content="Artificial intelligence and machine learning.",
        chunk_index=0,
        page_number=1,
        score=0.9,
    )
    chunk_b = RetrievedChunk(
        chunk_id="chunk_b",
        document_id="doc_1",
        document_name="doc1.pdf",
        content="Deep neural networks for image recognition.",
        chunk_index=1,
        page_number=2,
        score=0.8,
    )
    chunk_c = RetrievedChunk(
        chunk_id="chunk_c",
        document_id="doc_2",
        document_name="doc2.pdf",
        content="Natural language processing with transformers.",
        chunk_index=0,
        page_number=1,
        score=0.7,
    )

    # Dense ranks: chunk_a (rank 1), chunk_b (rank 2)
    dense_results = [chunk_a, chunk_b]
    # BM25 ranks: chunk_b (rank 1), chunk_c (rank 2)
    bm25_results = [chunk_b, chunk_c]

    fused = fusion.fuse(dense_results, bm25_results)

    # chunk_b is in both lists: dense rank 2, bm25 rank 1
    # rrf_score(b) = 1/(60+2) + 1/(60+1) = 1/62 + 1/61 = 0.016129 + 0.016393 = 0.032522
    # chunk_a: dense rank 1 -> rrf_score(a) = 1/(60+1) = 1/61 = 0.016393
    # chunk_c: bm25 rank 2 -> rrf_score(c) = 1/(60+2) = 1/62 = 0.016129

    assert len(fused) == 3
    # First should be chunk_b because it matched both dense and BM25!
    assert fused[0].chunk_id == "chunk_b"
    assert fused[0].dense_rank == 2
    assert fused[0].bm25_rank == 1
    assert pytest.approx(fused[0].score, abs=1e-5) == (1 / 62 + 1 / 61)
    assert fused[0].rrf_score == fused[0].score

    # Second should be chunk_a
    assert fused[1].chunk_id == "chunk_a"
    assert fused[1].dense_rank == 1
    assert fused[1].bm25_rank is None
    assert pytest.approx(fused[1].score, abs=1e-5) == (1 / 61)

    # Third should be chunk_c
    assert fused[2].chunk_id == "chunk_c"
    assert fused[2].dense_rank is None
    assert fused[2].bm25_rank == 2
    assert pytest.approx(fused[2].score, abs=1e-5) == (1 / 62)


def test_rrf_fusion_top_k_truncation():
    fusion = ReciprocalRankFusion(k=60)

    dense_chunks = [
        RetrievedChunk(
            chunk_id=f"chunk_{i}",
            document_id="doc_1",
            document_name="doc.pdf",
            content=f"Content {i}",
            chunk_index=i,
            score=0.9 - i * 0.1,
        )
        for i in range(5)
    ]

    fused = fusion.fuse(dense_chunks, [], top_k=2)
    assert len(fused) == 2
    assert fused[0].chunk_id == "chunk_0"
    assert fused[1].chunk_id == "chunk_1"
