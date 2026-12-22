import time
from typing import Optional, Union
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.models.query_log import QueryLog
from app.models.user import User
from app.providers.llm.factory import get_llm_provider
from app.rag.context import ContextBuilder
from app.rag.generation import BaselineGenerator
from app.rag.reranking import BaseReranker, get_reranker
from app.rag.retrieval.bm25 import BM25Retriever
from app.rag.retrieval.dense import DenseRetriever
from app.rag.retrieval.factory import get_retriever
from app.rag.retrieval.hybrid import HybridRetriever
from app.repositories.document_repository import DocumentRepository
from app.schemas.rag import GenerationMetrics, RAGQueryRequest, RAGQueryResponse, RetrievalMetrics, SourceMetadata
from app.services.cache_service import CacheService
from app.services.workspace_service import WorkspaceService
from app.rag.adaptive.factory import get_adaptive_router
from app.rag.adaptive.types import AdaptiveMetadata
from app.rag.advanced.pipeline import AdvancedRAGPipeline
from app.rag.advanced.types import AdvancedRAGConfig, AdvancedRAGMetadata
from app.rag.compression.factory import get_compressor
from app.rag.compression.types import CompressionMetadata
from app.rag.verification.factory import get_verifier
from app.rag.verification.types import VerificationMetadata


class RAGService:
    """Orchestrates end-to-end multi-stage RAG pipeline: authorization, retrieval, reranking, context compression, LLM generation, answer verification, retry, metrics, and query logging."""

    def __init__(
        self,
        db_session: AsyncSession,
        retriever: Optional[Union[DenseRetriever, BM25Retriever, HybridRetriever]] = None,
        reranker: Optional[BaseReranker] = None,
        context_builder: Optional[ContextBuilder] = None,
        generator: Optional[BaselineGenerator] = None,
    ):
        self.db_session = db_session
        self.retriever = retriever
        self.reranker = reranker
        self.context_builder = context_builder or ContextBuilder()
        self.generator = generator or BaselineGenerator()
        self.workspace_service = WorkspaceService(db_session)
        self.doc_repo = DocumentRepository(db_session)

    async def execute_query(
        self, request: RAGQueryRequest, current_user: User
    ) -> RAGQueryResponse:
        total_start = time.perf_counter()

        # 1. Verify workspace authorization & membership
        workspace = await self.workspace_service.get_workspace(
            request.workspace_id, current_user
        )

        # 1.5 Check Cache First
        cache_service = CacheService(self.db_session)
        t_cache0 = time.perf_counter()
        cached = await cache_service.get(
            query=request.query,
            workspace_id=request.workspace_id,
            collection_id=request.collection_id,
            retrieval_strategy=request.retrieval_strategy,
            reranking_enabled=request.reranking_enabled,
            compression_enabled=request.compression_enabled,
            verification_enabled=request.verification_enabled,
            advanced_rag_config=request.advanced_rag,
        )
        cache_lookup_ms = round((time.perf_counter() - t_cache0) * 1000.0, 2)

        if cached is not None:
            cached_resp_dict, cache_type = cached
            cached_resp = RAGQueryResponse.model_validate(cached_resp_dict)
            tot_hit_ms = round((time.perf_counter() - total_start) * 1000.0, 2)
            if cached_resp.performance_trace is None:
                cached_resp.performance_trace = {}
            cached_resp.performance_trace["cache_lookup_ms"] = cache_lookup_ms
            cached_resp.performance_trace["total_ms"] = tot_hit_ms
            cached_resp.total_latency_ms = tot_hit_ms
            try:
                query_log = QueryLog(
                    workspace_id=request.workspace_id,
                    user_id=current_user.id,
                    query=request.query,
                    top_k=cached_resp.retrieval.top_k,
                    retrieved_chunks=cached_resp.retrieval.returned_chunks,
                    retrieval_latency_ms=0.0,
                    generation_latency_ms=0.0,
                    total_latency_ms=tot_hit_ms,
                    llm_provider=cached_resp.generation.provider,
                    llm_model=cached_resp.generation.model,
                    retrieval_strategy=cached_resp.retrieval_strategy,
                    reranking_enabled=cached_resp.reranking_enabled,
                    experiment_id=request.experiment_id,
                    cache_hit=True,
                    cache_type=cache_type,
                )
                self.db_session.add(query_log)
                await self.db_session.commit()
            except Exception as e:
                logger.error("query_log_cache_hit_failed", error=str(e))
                await self.db_session.rollback()
            return cached_resp

        # Check if adaptive mode is requested or configured
        req_strat = str(request.retrieval_strategy or "").lower().strip()
        if request.adaptive_enabled is True or req_strat == "adaptive":
            is_adaptive = True
        elif request.adaptive_enabled is False:
            is_adaptive = False
        elif req_strat != "":
            is_adaptive = False
        else:
            is_adaptive = settings.ADAPTIVE_RAG_ENABLED

        query_analysis_latency_ms = 0.0
        adaptive_meta: Optional[AdaptiveMetadata] = None

        if is_adaptive:
            router = get_adaptive_router()
            plan, analysis, query_analysis_latency_ms = router.route(request.query)
            strat_name = plan.strategy
            is_rerank_enabled = (
                request.reranking_enabled
                if request.reranking_enabled is not None
                else plan.reranking_enabled
            )
            candidate_top_k = plan.candidate_top_k
            final_top_k = request.top_k or plan.final_top_k
            adaptive_meta = router.build_metadata(plan, analysis)
        else:
            strat_name = str(
                request.retrieval_strategy or settings.RETRIEVAL_STRATEGY
            ).lower().strip()
            is_rerank_enabled = (
                request.reranking_enabled
                if request.reranking_enabled is not None
                else settings.RERANKING_ENABLED
            )
            final_top_k = request.top_k or settings.RAG_DEFAULT_TOP_K
            candidate_top_k = (
                settings.RERANKER_CANDIDATES if is_rerank_enabled else final_top_k
            )

        is_compress_enabled = (
            request.compression_enabled
            if request.compression_enabled is not None
            else settings.CONTEXT_COMPRESSION_ENABLED
        )

        is_verify_enabled = (
            request.verification_enabled
            if request.verification_enabled is not None
            else settings.ANSWER_VERIFICATION_ENABLED
        )

        # Phase 12 Advanced RAG Pipeline execution
        adv_pipeline = AdvancedRAGPipeline(provider_name=self.generator.llm_provider.provider_name)
        adv_config = None
        if isinstance(request.advanced_rag, dict):
            adv_config = AdvancedRAGConfig(**request.advanced_rag)
        elif isinstance(request.advanced_rag, AdvancedRAGConfig):
            adv_config = request.advanced_rag

        active_query, search_queries, hyde_res, adv_meta = await adv_pipeline.process_query(
            query=request.query, config=adv_config
        )

        logger.info(
            "rag_query_started",
            workspace_id=str(request.workspace_id),
            user_id=str(current_user.id),
            query=request.query,
            active_query=active_query,
            final_top_k=final_top_k,
            candidate_top_k=candidate_top_k,
            retrieval_strategy=strat_name,
            reranking_enabled=is_rerank_enabled,
            adaptive_enabled=is_adaptive,
            compression_enabled=is_compress_enabled,
            verification_enabled=is_verify_enabled,
            advanced_enabled=adv_meta.enabled,
        )

        # Select retriever
        active_retriever = self.retriever or get_retriever(strat_name)

        # 2. Check if workspace has completed documents
        docs = await self.doc_repo.list_by_workspace(request.workspace_id)
        completed_docs = [
            d for d in docs
            if (d.status.value if hasattr(d.status, "value") else str(d.status)) == "COMPLETED"
        ]

        if request.collection_id:
            completed_docs = [d for d in completed_docs if d.collection_id == request.collection_id]

        if not completed_docs:
            total_latency = round((time.perf_counter() - total_start) * 1000, 2)
            return RAGQueryResponse(
                answer="No indexed documents are available in this workspace. Upload and process a document before querying.",
                sources=[],
                retrieval=RetrievalMetrics(
                    top_k=final_top_k,
                    returned_chunks=0,
                    retrieval_latency_ms=0.0,
                    retrieval_strategy=strat_name,
                    reranking_enabled=is_rerank_enabled,
                    reranker_provider=settings.RERANKER_PROVIDER if is_rerank_enabled else None,
                    reranker_model=settings.RERANKER_MODEL if is_rerank_enabled else None,
                    reranking_latency_ms=0.0,
                    candidate_chunks=0,
                    reranked_chunks=0,
                    adaptive_enabled=is_adaptive,
                    adaptive=adaptive_meta,
                    query_analysis_latency_ms=round(query_analysis_latency_ms, 2),
                    advanced_enabled=adv_meta.enabled,
                    advanced=adv_meta,
                    transformation_latency_ms=adv_meta.transformation_latency_ms,
                ),
                generation=GenerationMetrics(
                    provider=self.generator.llm_provider.provider_name,
                    model=self.generator.llm_provider.model_name,
                    generation_latency_ms=0.0,
                ),
                total_latency_ms=total_latency,
                retrieval_strategy=strat_name,
                reranking_enabled=is_rerank_enabled,
                reranking_latency_ms=0.0,
                adaptive_enabled=is_adaptive,
                adaptive=adaptive_meta,
                query_analysis_latency_ms=round(query_analysis_latency_ms, 2),
                compression=CompressionMetadata(enabled=is_compress_enabled) if is_compress_enabled else None,
                verification=VerificationMetadata(enabled=is_verify_enabled) if is_verify_enabled else None,
                advanced_enabled=adv_meta.enabled,
                advanced=adv_meta,
            )

        # 3. Stage 1: Retrieval (Fetch candidate pool)
        retrieval_start = time.perf_counter()

        if hyde_res and hyde_res.used_for_retrieval and hyde_res.hypothetical_document:
            dense_retriever = self.retriever or get_retriever("dense")
            candidate_chunks = await dense_retriever.retrieve(
                workspace_id=request.workspace_id,
                query=hyde_res.hypothetical_document,
                top_k=candidate_top_k,
                db_session=self.db_session,
            )
        elif len(search_queries) > 1:
            candidate_chunks, _ = await adv_pipeline.multi_query_retriever.retrieve_and_fuse(
                retriever=active_retriever,
                workspace_id=request.workspace_id,
                queries=search_queries,
                top_k=candidate_top_k,
                db_session=self.db_session,
                strategy_name=strat_name,
            )
        else:
            candidate_chunks = await active_retriever.retrieve(
                workspace_id=request.workspace_id,
                query=active_query,
                top_k=candidate_top_k,
                db_session=self.db_session,
            )

        if request.collection_id:
            valid_doc_ids = {str(d.id) for d in completed_docs}
            candidate_chunks = [
                c for c in candidate_chunks
                if str(getattr(c, "document_id", c.get("document_id") if isinstance(c, dict) else "")) in valid_doc_ids
            ]

        retrieval_latency_ms = round((time.perf_counter() - retrieval_start) * 1000, 2)

        logger.info(
            "rag_retrieval_completed",
            workspace_id=str(request.workspace_id),
            candidate_count=len(candidate_chunks),
            latency_ms=retrieval_latency_ms,
            retrieval_strategy=strat_name,
        )

        if not candidate_chunks:
            total_latency = round((time.perf_counter() - total_start) * 1000, 2)
            return RAGQueryResponse(
                answer="I couldn't find enough relevant information in the workspace documents to answer this question.",
                sources=[],
                retrieval=RetrievalMetrics(
                    top_k=final_top_k,
                    returned_chunks=0,
                    retrieval_latency_ms=retrieval_latency_ms,
                    retrieval_strategy=strat_name,
                    reranking_enabled=is_rerank_enabled,
                    reranker_provider=settings.RERANKER_PROVIDER if is_rerank_enabled else None,
                    reranker_model=settings.RERANKER_MODEL if is_rerank_enabled else None,
                    reranking_latency_ms=0.0,
                    candidate_chunks=0,
                    reranked_chunks=0,
                    adaptive_enabled=is_adaptive,
                    adaptive=adaptive_meta,
                    query_analysis_latency_ms=round(query_analysis_latency_ms, 2),
                    advanced_enabled=adv_meta.enabled,
                    advanced=adv_meta,
                    transformation_latency_ms=adv_meta.transformation_latency_ms,
                ),
                generation=GenerationMetrics(
                    provider=self.generator.llm_provider.provider_name,
                    model=self.generator.llm_provider.model_name,
                    generation_latency_ms=0.0,
                ),
                total_latency_ms=total_latency,
                retrieval_strategy=strat_name,
                reranking_enabled=is_rerank_enabled,
                reranking_latency_ms=0.0,
                adaptive_enabled=is_adaptive,
                adaptive=adaptive_meta,
                query_analysis_latency_ms=round(query_analysis_latency_ms, 2),
                compression=CompressionMetadata(enabled=is_compress_enabled) if is_compress_enabled else None,
                verification=VerificationMetadata(enabled=is_verify_enabled) if is_verify_enabled else None,
                advanced_enabled=adv_meta.enabled,
                advanced=adv_meta,
            )

        # 4. Stage 2: Reranking (Cross-Encoder)
        reranking_latency_ms = 0.0
        active_reranker = self.reranker or get_reranker(
            settings.RERANKER_PROVIDER if is_rerank_enabled else "noop"
        )
        rerank_prov = settings.RERANKER_PROVIDER if is_rerank_enabled else None
        rerank_mod = settings.RERANKER_MODEL if is_rerank_enabled else None

        if is_rerank_enabled and candidate_chunks:
            rerank_start = time.perf_counter()
            final_chunks = active_reranker.rerank(
                query=active_query,
                chunks=candidate_chunks,
                top_k=final_top_k,
            )
            reranking_latency_ms = round((time.perf_counter() - rerank_start) * 1000, 2)
            logger.info(
                "rag_reranking_completed",
                workspace_id=str(request.workspace_id),
                reranked_count=len(final_chunks),
                latency_ms=reranking_latency_ms,
            )
        else:
            final_chunks = candidate_chunks[:final_top_k]

        # Stage 2.5: Parent-Child Context Reconstruction
        if adv_meta.parent_child_enabled and final_chunks:
            final_chunks, adv_meta = await adv_pipeline.reconstruct_parent_context(
                final_chunks, request.workspace_id, self.db_session, config=adv_config, meta=adv_meta
            )

        # 5. Stage 3: Context Building & Compression
        comp_meta: Optional[CompressionMetadata] = None
        if is_compress_enabled:
            compressor = get_compressor()
            comp_res = compressor.compress(request.query, final_chunks)
            context_str = comp_res.compressed_context
            comp_meta = CompressionMetadata(
                enabled=True,
                original_context_chars=comp_res.original_context_chars,
                compressed_context_chars=comp_res.compressed_context_chars,
                compression_ratio=comp_res.compression_ratio,
                original_chunk_count=comp_res.original_chunk_count,
                retained_chunk_count=comp_res.retained_chunk_count,
                latency_ms=comp_res.compression_latency_ms,
            )
        else:
            context_str = self.context_builder.build_context(final_chunks)

        # 6. Stage 4: LLM Generation & Verification Retry
        generation_start = time.perf_counter()
        llm_resp = await self.generator.generate_answer(
            query=request.query, context=context_str
        )
        generation_latency_ms = round((time.perf_counter() - generation_start) * 1000, 2)

        ver_meta: Optional[VerificationMetadata] = None
        if is_verify_enabled:
            verifier = get_verifier()
            ver_res = verifier.verify(llm_resp.content, context_str)

            retry_attempted = False
            retry_succeeded = False

            # Single Retry Logic if verification fails & retry is enabled
            if (not ver_res.verified) and settings.ANSWER_VERIFICATION_RETRY_ENABLED:
                retry_attempted = True
                retry_gen_start = time.perf_counter()
                strict_context = (
                    f"{context_str}\n\n"
                    "CRITICAL GROUNDING INSTRUCTION: Your previous answer contained unverified statements. "
                    "Rely STRICTLY and ONLY on facts explicitly stated in the source text above."
                )
                retry_llm_resp = await self.generator.generate_answer(
                    query=request.query, context=strict_context
                )
                retry_gen_latency = round((time.perf_counter() - retry_gen_start) * 1000, 2)
                generation_latency_ms += retry_gen_latency

                retry_ver_res = verifier.verify(retry_llm_resp.content, context_str)
                retry_succeeded = retry_ver_res.verified

                # Use retry result
                llm_resp = retry_llm_resp
                ver_res = retry_ver_res

            ver_meta = VerificationMetadata(
                enabled=True,
                verified=ver_res.verified,
                confidence=ver_res.confidence,
                supported_claim_count=ver_res.supported_claim_count,
                partially_supported_claim_count=ver_res.partially_supported_claim_count,
                unsupported_claim_count=ver_res.unsupported_claim_count,
                reason=ver_res.reason,
                retry_attempted=retry_attempted,
                retry_succeeded=retry_succeeded,
                latency_ms=ver_res.verification_latency_ms,
            )

        total_latency_ms = round((time.perf_counter() - total_start) * 1000, 2)

        logger.info(
            "rag_generation_completed",
            workspace_id=str(request.workspace_id),
            provider=llm_resp.provider,
            model=llm_resp.model,
            generation_latency_ms=generation_latency_ms,
            total_latency_ms=total_latency_ms,
            retrieval_strategy=strat_name,
            reranking_enabled=is_rerank_enabled,
            compression_enabled=is_compress_enabled,
            verification_enabled=is_verify_enabled,
        )

        # 7. Format Sources List (Preserve full citation metadata)
        sources = []
        for c in final_chunks:
            if isinstance(c, dict):
                doc_id_val = c.get("document_id")
                doc_name_val = c.get("document_name", "Document")
                chunk_id_val = c.get("chunk_id")
                chunk_idx_val = c.get("chunk_index", 0)
                page_num_val = c.get("page_number", 1)
                score_val = c.get("score", 0.0)
                strat_val = c.get("retrieval_strategy", strat_name)
                rerank_score_val = c.get("rerank_score")
                rerank_rank_val = c.get("rerank_rank")
            else:
                doc_id_val = c.document_id
                doc_name_val = c.document_name
                chunk_id_val = c.chunk_id
                chunk_idx_val = c.chunk_index
                page_num_val = c.page_number or 1
                score_val = c.score
                strat_val = c.retrieval_strategy
                rerank_score_val = c.rerank_score
                rerank_rank_val = c.rerank_rank

            doc_uuid = request.workspace_id
            if doc_id_val:
                try:
                    doc_uuid = UUID(str(doc_id_val))
                except Exception:
                    pass

            sources.append(
                SourceMetadata(
                    document_id=doc_uuid,
                    document_name=doc_name_val,
                    chunk_id=str(chunk_id_val) if chunk_id_val else None,
                    chunk_index=chunk_idx_val,
                    page_number=page_num_val,
                    score=score_val,
                    retrieval_strategy=strat_val,
                    rerank_score=rerank_score_val,
                    rerank_rank=rerank_rank_val,
                )
            )

        # 8. Persist Query Log
        try:
            query_log = QueryLog(
                workspace_id=request.workspace_id,
                user_id=current_user.id,
                query=request.query,
                top_k=final_top_k,
                retrieved_chunks=len(final_chunks),
                retrieval_latency_ms=retrieval_latency_ms,
                generation_latency_ms=generation_latency_ms,
                total_latency_ms=total_latency_ms,
                llm_provider=llm_resp.provider,
                llm_model=llm_resp.model,
                retrieval_strategy=strat_name,
                reranking_enabled=is_rerank_enabled,
                reranker_provider=rerank_prov,
                reranker_model=rerank_mod,
                reranking_latency_ms=reranking_latency_ms,
                adaptive_enabled=is_adaptive,
                adaptive_query_type=adaptive_meta.query_type if adaptive_meta else None,
                adaptive_confidence=adaptive_meta.confidence if adaptive_meta else None,
                adaptive_strategy=adaptive_meta.selected_strategy if adaptive_meta else None,
                adaptive_reason=adaptive_meta.reason if adaptive_meta else None,
                query_analysis_latency_ms=round(query_analysis_latency_ms, 2),
                compression_enabled=is_compress_enabled,
                original_context_chars=comp_meta.original_context_chars if comp_meta else 0,
                compressed_context_chars=comp_meta.compressed_context_chars if comp_meta else 0,
                compression_ratio=comp_meta.compression_ratio if comp_meta else 1.0,
                compression_latency_ms=comp_meta.latency_ms if comp_meta else 0.0,
                original_chunk_count=comp_meta.original_chunk_count if comp_meta else 0,
                retained_chunk_count=comp_meta.retained_chunk_count if comp_meta else 0,
                verification_enabled=is_verify_enabled,
                verification_verified=ver_meta.verified if ver_meta else None,
                verification_confidence=ver_meta.confidence if ver_meta else None,
                supported_claim_count=ver_meta.supported_claim_count if ver_meta else 0,
                partially_supported_claim_count=ver_meta.partially_supported_claim_count if ver_meta else 0,
                unsupported_claim_count=ver_meta.unsupported_claim_count if ver_meta else 0,
                verification_latency_ms=ver_meta.latency_ms if ver_meta else 0.0,
                verification_retry_attempted=ver_meta.retry_attempted if ver_meta else False,
                verification_retry_succeeded=ver_meta.retry_succeeded if ver_meta else False,
                experiment_id=request.experiment_id,
                cache_hit=False,
                cache_type="miss",
            )
            self.db_session.add(query_log)
            await self.db_session.commit()
        except Exception as e:
            logger.error("query_log_persistence_failed", error=str(e))
            await self.db_session.rollback()

        emb_ms = round(getattr(active_retriever, "last_embedding_latency_ms", 0.0), 2)
        dense_ms = round(getattr(active_retriever, "last_dense_latency_ms", retrieval_latency_ms if strat_name == "dense" else 0.0), 2)
        bm25_ms = round(getattr(active_retriever, "last_bm25_latency_ms", retrieval_latency_ms if strat_name == "bm25" else 0.0), 2)
        fusion_ms = round(getattr(active_retriever, "last_fusion_latency_ms", 0.0), 2)

        perf_trace = {
            "query_processing_ms": round(query_analysis_latency_ms, 2),
            "embedding_ms": emb_ms,
            "dense_retrieval_ms": dense_ms,
            "bm25_ms": bm25_ms,
            "hybrid_fusion_ms": fusion_ms,
            "reranking_ms": round(reranking_latency_ms, 2),
            "compression_ms": round(comp_meta.latency_ms, 2) if comp_meta else 0.0,
            "generation_ms": round(generation_latency_ms, 2),
            "verification_ms": round(ver_meta.latency_ms, 2) if ver_meta else 0.0,
            "cache_lookup_ms": cache_lookup_ms,
            "total_ms": total_latency_ms,
        }

        response = RAGQueryResponse(
            answer=llm_resp.content,
            sources=sources,
            retrieval=RetrievalMetrics(
                top_k=final_top_k,
                returned_chunks=len(final_chunks),
                retrieval_latency_ms=retrieval_latency_ms,
                retrieval_strategy=strat_name,
                reranking_enabled=is_rerank_enabled,
                reranker_provider=rerank_prov,
                reranker_model=rerank_mod,
                reranking_latency_ms=reranking_latency_ms,
                candidate_chunks=len(candidate_chunks),
                reranked_chunks=len(final_chunks),
                adaptive_enabled=is_adaptive,
                adaptive=adaptive_meta,
                query_analysis_latency_ms=round(query_analysis_latency_ms, 2),
                compression_enabled=is_compress_enabled,
                compression=comp_meta,
                compression_latency_ms=comp_meta.latency_ms if comp_meta else 0.0,
                verification_enabled=is_verify_enabled,
                verification=ver_meta,
                verification_latency_ms=ver_meta.latency_ms if ver_meta else 0.0,
                verification_retry_triggered=ver_meta.retry_attempted if ver_meta else False,
                advanced_enabled=adv_meta.enabled,
                advanced=adv_meta,
                transformation_latency_ms=adv_meta.transformation_latency_ms,
            ),
            generation=GenerationMetrics(
                provider=llm_resp.provider,
                model=llm_resp.model,
                generation_latency_ms=generation_latency_ms,
            ),
            total_latency_ms=total_latency_ms,
            retrieval_strategy=strat_name,
            reranking_enabled=is_rerank_enabled,
            reranking_latency_ms=reranking_latency_ms,
            adaptive_enabled=is_adaptive,
            adaptive=adaptive_meta,
            query_analysis_latency_ms=round(query_analysis_latency_ms, 2),
            compression_enabled=is_compress_enabled,
            compression=comp_meta,
            compression_latency_ms=comp_meta.latency_ms if comp_meta else 0.0,
            verification_enabled=is_verify_enabled,
            verification=ver_meta,
            verification_latency_ms=ver_meta.latency_ms if ver_meta else 0.0,
            verification_retry_triggered=ver_meta.retry_attempted if ver_meta else False,
            advanced_enabled=adv_meta.enabled,
            advanced=adv_meta,
            performance_trace=perf_trace,
        )

        try:
            await cache_service.put(
                query=request.query,
                response_json=response.model_dump(mode="json"),
                workspace_id=request.workspace_id,
                collection_id=request.collection_id,
                retrieval_strategy=request.retrieval_strategy,
                reranking_enabled=request.reranking_enabled,
                compression_enabled=request.compression_enabled,
                verification_enabled=request.verification_enabled,
                advanced_rag_config=request.advanced_rag,
            )
        except Exception as e:
            logger.error("cache_put_failed", error=str(e))

        return response


