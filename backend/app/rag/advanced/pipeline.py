import time
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.rag.advanced.contextual.builder import ContextualChunkBuilder
from app.rag.advanced.hyde.generator import HyDEGenerator
from app.rag.advanced.parent_child.retriever import ParentChildRetriever
from app.rag.advanced.query_processing.expander import QueryExpander
from app.rag.advanced.query_processing.multi_query import MultiQueryRetriever
from app.rag.advanced.query_processing.rewriter import QueryRewriter
from app.rag.advanced.types import (
    AdvancedRAGConfig,
    AdvancedRAGMetadata,
    ContextualRetrievalMetadata,
    HyDEResult,
    MultiQueryResult,
    ParentChildMetadata,
    QueryExpansionResult,
    QueryRewriteResult,
)
from app.rag.retrieval.types import RetrievedChunk


class AdvancedRAGPipeline:
    """Master orchestrator for Phase 12 Advanced RAG techniques."""

    def __init__(self, provider_name: Optional[str] = None):
        self.provider_name = provider_name or settings.LLM_PROVIDER
        self.rewriter = QueryRewriter(self.provider_name)
        self.expander = QueryExpander(self.provider_name)
        self.multi_query_retriever = MultiQueryRetriever(self.provider_name)
        self.hyde_generator = HyDEGenerator(self.provider_name)
        self.parent_child_retriever = ParentChildRetriever()

    async def process_query(
        self,
        query: str,
        config: Optional[AdvancedRAGConfig] = None,
    ) -> Tuple[str, List[str], Optional[HyDEResult], AdvancedRAGMetadata]:
        """Executes Advanced Query Processing (Rewriting, Expansion, Multi-Query, HyDE)."""
        start_time = time.perf_counter()

        is_global_enabled = (
            config.enabled
            if (config and config.enabled is not None)
            else settings.ADVANCED_RAG_ENABLED
        )

        is_rewrite_enabled = is_global_enabled or (config and config.query_rewriting is True) or settings.QUERY_REWRITING_ENABLED
        is_expand_enabled = is_global_enabled or (config and config.query_expansion is True) or settings.QUERY_EXPANSION_ENABLED
        is_multi_enabled = is_global_enabled or (config and config.multi_query is True) or settings.MULTI_QUERY_ENABLED
        is_hyde_enabled = is_global_enabled or (config and config.hyde is True) or settings.HYDE_ENABLED
        is_pc_enabled = is_global_enabled or (config and config.parent_child is True) or settings.PARENT_CHILD_ENABLED
        is_contextual_enabled = is_global_enabled or (config and config.contextual_retrieval is True) or settings.CONTEXTUAL_RETRIEVAL_ENABLED

        active_query = query
        rewrite_res: Optional[QueryRewriteResult] = None
        expand_res: Optional[QueryExpansionResult] = None
        multi_res: Optional[MultiQueryResult] = None
        hyde_res: Optional[HyDEResult] = None

        # 1. Query Rewriting
        if is_rewrite_enabled:
            rewrite_res = await self.rewriter.rewrite(query)
            if rewrite_res.rewritten:
                active_query = rewrite_res.rewritten_query

        # 2. Query Expansion
        expanded_queries: List[str] = [active_query]
        if is_expand_enabled:
            exp_count = config.query_expansion_count if (config and config.query_expansion_count) else settings.QUERY_EXPANSION_COUNT
            expand_res = await self.expander.expand(active_query, count=exp_count)
            if expand_res.expanded_queries:
                expanded_queries = expand_res.expanded_queries

        # 3. Multi-Query Retrieval
        if is_multi_enabled:
            mq_count = config.multi_query_count if (config and config.multi_query_count) else settings.MULTI_QUERY_COUNT
            multi_res = await self.multi_query_retriever.generate_queries(active_query, count=mq_count)
            if multi_res.generated_queries:
                expanded_queries = multi_res.generated_queries

        # 4. HyDE (Hypothetical Document Embeddings)
        if is_hyde_enabled:
            hyde_res = await self.hyde_generator.generate_hypothetical_document(active_query)

        transformation_latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        meta = AdvancedRAGMetadata(
            enabled=any([is_rewrite_enabled, is_expand_enabled, is_multi_enabled, is_hyde_enabled, is_pc_enabled, is_contextual_enabled]),
            query_rewriting_enabled=is_rewrite_enabled,
            original_query=query,
            rewritten_query=rewrite_res.rewritten_query if rewrite_res else None,
            query_rewriting_latency_ms=rewrite_res.transformation_latency_ms if rewrite_res else 0.0,
            query_expansion_enabled=is_expand_enabled,
            expanded_queries=expand_res.expanded_queries if expand_res else [],
            query_expansion_latency_ms=expand_res.expansion_latency_ms if expand_res else 0.0,
            multi_query_enabled=is_multi_enabled,
            multi_queries=multi_res.generated_queries if multi_res else [],
            multi_query_count=multi_res.query_count if multi_res else 0,
            multi_query_latency_ms=multi_res.retrieval_latency_ms if multi_res else 0.0,
            hyde_enabled=is_hyde_enabled,
            hyde_document=hyde_res.hypothetical_document if hyde_res else None,
            hyde_document_length=hyde_res.document_length if hyde_res else 0,
            hyde_latency_ms=hyde_res.generation_latency_ms if hyde_res else 0.0,
            parent_child_enabled=is_pc_enabled,
            contextual_retrieval_enabled=is_contextual_enabled,
            transformation_latency_ms=transformation_latency_ms,
        )

        return active_query, expanded_queries, hyde_res, meta

    async def reconstruct_parent_context(
        self,
        retrieved_chunks: List[RetrievedChunk],
        workspace_id: UUID,
        db_session: AsyncSession,
        config: Optional[AdvancedRAGConfig] = None,
        meta: Optional[AdvancedRAGMetadata] = None,
    ) -> Tuple[List[RetrievedChunk], Optional[AdvancedRAGMetadata]]:
        """Reconstructs parent section context when parent-child retrieval is enabled."""
        is_pc_enabled = (
            meta.parent_child_enabled
            if meta
            else (config.parent_child if (config and config.parent_child is not None) else settings.PARENT_CHILD_ENABLED)
        )

        if not is_pc_enabled:
            return retrieved_chunks, meta

        reconstructed, pc_meta = await self.parent_child_retriever.reconstruct_parent_context(
            retrieved_chunks, workspace_id, db_session
        )

        if meta:
            meta.parent_chunks_reconstructed = pc_meta.parent_chunks_reconstructed
            meta.total_parent_context_chars = pc_meta.total_parent_context_chars

        return reconstructed, meta
