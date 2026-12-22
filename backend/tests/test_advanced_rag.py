import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, patch

from app.core.config import settings
from app.models.document_chunk import DocumentChunk
from app.rag.advanced.contextual.builder import ContextualChunkBuilder
from app.rag.advanced.hyde.generator import HyDEGenerator
from app.rag.advanced.parent_child.retriever import ParentChildRetriever
from app.rag.advanced.pipeline import AdvancedRAGPipeline
from app.rag.advanced.query_processing.expander import QueryExpander
from app.rag.advanced.query_processing.multi_query import MultiQueryRetriever
from app.rag.advanced.query_processing.rewriter import QueryRewriter
from app.rag.advanced.types import AdvancedRAGConfig, AdvancedRAGMetadata
from app.rag.retrieval.fusion import ReciprocalRankFusion
from app.rag.retrieval.types import RetrievedChunk
from app.schemas.rag import RAGQueryRequest


@pytest.mark.asyncio
async def test_advanced_rag_config_defaults():
    assert settings.ADVANCED_RAG_ENABLED is False
    assert settings.QUERY_REWRITING_ENABLED is False
    assert settings.QUERY_EXPANSION_ENABLED is False
    assert settings.QUERY_EXPANSION_COUNT == 3
    assert settings.MULTI_QUERY_ENABLED is False
    assert settings.MULTI_QUERY_COUNT == 3
    assert settings.HYDE_ENABLED is False
    assert settings.HYDE_MAX_TOKENS == 512
    assert settings.PARENT_CHILD_ENABLED is False
    assert settings.CONTEXTUAL_RETRIEVAL_ENABLED is False


@pytest.mark.asyncio
async def test_query_rewriter_fallback():
    rewriter = QueryRewriter(provider_name="mock")
    res = await rewriter.rewrite("  ")
    assert res.rewritten is False
    assert res.rewritten_query == "  "

    res2 = await rewriter.rewrite("How does semantic search work?")
    assert res2.original_query == "How does semantic search work?"
    assert isinstance(res2.rewritten_query, str)


@pytest.mark.asyncio
async def test_query_expander_deduplication():
    expander = QueryExpander(provider_name="mock")
    res = await expander.expand("BM25 parameters", count=3)
    assert res.original_query == "BM25 parameters"
    assert len(res.expanded_queries) >= 1
    assert res.expanded_queries[0] == "BM25 parameters"
    # Deduplication check
    assert len(res.expanded_queries) == len(set(res.expanded_queries))


@pytest.mark.asyncio
async def test_multi_query_retriever_rrf_fusion():
    fusion = ReciprocalRankFusion(k=60)
    c1 = RetrievedChunk(chunk_id="c1", document_id="d1", document_name="doc.md", content="BM25 k1 parameter", page_number=1, chunk_index=0, score=0.9, retrieval_strategy="dense")
    c2 = RetrievedChunk(chunk_id="c2", document_id="d1", document_name="doc.md", content="BM25 b parameter", page_number=1, chunk_index=1, score=0.8, retrieval_strategy="bm25")

    fused = fusion.fuse_multiple([[c1], [c1, c2]], top_k=5)
    assert len(fused) == 2
    assert fused[0].chunk_id == "c1"
    # c1 appeared in two lists, so it has higher RRF score
    assert fused[0].score > fused[1].score


@pytest.mark.asyncio
async def test_hyde_generator_isolation():
    hyde_gen = HyDEGenerator(provider_name="mock")
    res = await hyde_gen.generate_hypothetical_document("Why use Cross-Encoder reranking?")
    assert res.query == "Why use Cross-Encoder reranking?"
    assert isinstance(res.hypothetical_document, str)
    assert res.used_for_retrieval is True


@pytest.mark.asyncio
async def test_contextual_chunk_builder():
    ctx_text = ContextualChunkBuilder.build_contextual_content(
        content="Reranking improves precision.",
        document_name="architecture.md",
        section_heading="Retrieval Pipeline",
        page_number=2,
    )
    assert "[Document: architecture.md | Section: Retrieval Pipeline | Page: 2]" in ctx_text
    assert "Reranking improves precision." in ctx_text

    extracted = ContextualChunkBuilder.extract_search_text("Original text", {"contextual_content": ctx_text})
    assert extracted == ctx_text


@pytest.mark.asyncio
async def test_parent_child_context_reconstruction():
    pc_retriever = ParentChildRetriever()
    ws_id = uuid4()
    p_id = uuid4()

    child_chunk = RetrievedChunk(
        chunk_id="child1",
        document_id=str(uuid4()),
        document_name="doc.md",
        content="Child sentence content.",
        page_number=1,
        chunk_index=0,
        score=0.95,
        retrieval_strategy="dense",
        metadata_json={"parent_chunk_id": str(p_id), "parent_content": "Full parent section text content including child sentence content."},
    )

    mock_db = AsyncMock()
    # Mock db scalars return
    mock_db.execute.return_value.scalars.return_value.all.return_value = []

    reconstructed, meta = await pc_retriever.reconstruct_parent_context([child_chunk], ws_id, mock_db)
    assert len(reconstructed) == 1
    assert meta.enabled is True
    assert meta.parent_chunks_reconstructed == 1
    assert "Full parent section text content" in reconstructed[0].content


@pytest.mark.asyncio
async def test_advanced_rag_pipeline_orchestration():
    pipeline = AdvancedRAGPipeline(provider_name="mock")
    cfg = AdvancedRAGConfig(
        enabled=True,
        query_rewriting=True,
        query_expansion=True,
        multi_query=True,
        hyde=True,
        parent_child=True,
    )

    query = "What parameters control BM25?"
    active_q, search_qs, hyde_res, meta = await pipeline.process_query(query, config=cfg)

    assert meta.enabled is True
    assert meta.query_rewriting_enabled is True
    assert meta.query_expansion_enabled is True
    assert meta.multi_query_enabled is True
    assert meta.hyde_enabled is True
    assert meta.parent_child_enabled is True
    assert len(search_qs) >= 1
