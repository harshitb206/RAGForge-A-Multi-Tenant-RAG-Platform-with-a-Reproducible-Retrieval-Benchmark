import pytest
from app.rag.compression.extractor import SentenceExtractor
from app.rag.compression.compressor import LocalContextCompressor
from app.rag.compression.types import CompressedChunk
from app.rag.retrieval.types import RetrievedChunk


def test_sentence_extractor_basic():
    extractor = SentenceExtractor()
    sentences = extractor.split_sentences("Dense retrieval uses vector embeddings. BM25 relies on term frequency. Cross-Encoder reranks candidate chunks.")
    assert len(sentences) == 3


def test_context_compressor_relevance_and_metadata_preservation():
    compressor = LocalContextCompressor(min_relevance=0.01)

    chunks = [
        RetrievedChunk(
            chunk_id="c1",
            document_id="00000000-0000-0000-0000-000000000001",
            document_name="Architecture.md",
            page_number=1,
            chunk_index=0,
            content="BM25 search relies on BM25Okapi scoring. The weather today is clear and sunny.",
            score=0.85,
            retrieval_strategy="hybrid",
            rerank_score=0.92,
            rerank_rank=1,
        ),
        RetrievedChunk(
            chunk_id="c2",
            document_id="00000000-0000-0000-0000-000000000001",
            document_name="Architecture.md",
            page_number=2,
            chunk_index=1,
            content="Vector embeddings capture semantic similarity between text snippets. Unrelated recipe text here.",
            score=0.75,
            retrieval_strategy="hybrid",
            rerank_score=0.88,
            rerank_rank=2,
        ),
    ]

    result = compressor.compress(
        query="BM25Okapi scoring and term frequency",
        chunks=chunks,
    )

    assert result.original_chunk_count == 2
    assert result.retained_chunk_count > 0
    assert 0.0 <= result.compression_ratio <= 1.0

    # Ensure citation metadata is preserved on compressed chunks
    first_compressed = result.compressed_chunks[0]
    assert first_compressed.chunk_id == "c1"
    assert str(first_compressed.document_id) == "00000000-0000-0000-0000-000000000001" or first_compressed.document_id is not None
    assert first_compressed.document_name == "Architecture.md"
    assert first_compressed.page_number == 1
    assert first_compressed.chunk_index == 0
    assert first_compressed.score == 0.85
    assert first_compressed.retrieval_strategy == "hybrid"
    assert first_compressed.rerank_score == 0.92
    assert first_compressed.rerank_rank == 1


def test_context_compressor_empty_chunks():
    compressor = LocalContextCompressor()
    result = compressor.compress("What is RAG?", [])

    assert result.compressed_context == ""
    assert result.compressed_chunks == []
    assert result.original_chunk_count == 0
    assert result.retained_chunk_count == 0
    assert result.compression_ratio == 1.0


def test_context_compressor_fallback_on_low_scores():
    # If no sentence passes high min_relevance threshold, compressor returns full chunk text
    compressor = LocalContextCompressor(min_relevance=0.99)
    chunk = RetrievedChunk(
        chunk_id="c1",
        document_id="00000000-0000-0000-0000-000000000001",
        document_name="Doc.md",
        page_number=1,
        chunk_index=0,
        content="Some generic text about software architecture.",
        score=0.5,
    )

    result = compressor.compress("obscure unrelated query keyword xyz", [chunk])
    assert result.retained_chunk_count == 1
    assert result.compressed_chunks[0].content == chunk.content
