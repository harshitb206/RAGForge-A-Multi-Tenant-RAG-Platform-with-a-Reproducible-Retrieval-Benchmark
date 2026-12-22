import asyncio
import time
from typing import Any, List, Optional, Tuple
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.providers.llm.factory import get_llm_provider
from app.rag.advanced.types import MultiQueryResult
from app.rag.retrieval.fusion import ReciprocalRankFusion
from app.rag.retrieval.types import RetrievedChunk

MULTI_QUERY_SYSTEM_PROMPT = (
    "You are an AI assistant specialized in multi-perspective search query generation. "
    "Given a single input user query, generate N different versions or perspectives of the query. "
    "Each query should explore different angles, vocabulary, or domain perspectives. "
    "Output EACH query on a NEW line without numbers, bullet points, or quotes."
)


class MultiQueryRetriever:
    """Multi-Query Retrieval orchestrator using LLM generation and RRF fusion."""

    def __init__(self, provider_name: Optional[str] = None):
        self.provider_name = provider_name or settings.LLM_PROVIDER
        self.fusion = ReciprocalRankFusion(k=settings.RRF_K)

    async def generate_queries(self, query: str, count: Optional[int] = None) -> MultiQueryResult:
        """Generates N distinct search queries for multi-query retrieval."""
        start_time = time.perf_counter()
        clean_query = query.strip()
        num_queries = min(count or settings.MULTI_QUERY_COUNT, 10)

        if not clean_query or num_queries <= 1:
            return MultiQueryResult(
                original_query=query,
                generated_queries=[clean_query] if clean_query else [],
                query_count=1 if clean_query else 0,
                retrieval_latency_ms=0.0,
            )

        try:
            llm = get_llm_provider(self.provider_name)
            user_prompt = f"Generate {num_queries} distinct search query perspectives for: '{clean_query}'"
            response = await llm.generate(prompt=user_prompt, system_prompt=MULTI_QUERY_SYSTEM_PROMPT)

            raw_lines = response.content.strip().split("\n")
            queries: List[str] = [clean_query]

            for line in raw_lines:
                cleaned = line.strip()
                if cleaned and (cleaned[0].isdigit() or cleaned.startswith("-") or cleaned.startswith("*")):
                    cleaned = cleaned.lstrip("0123456789.-* ").strip()
                if cleaned and cleaned.startswith('"') and cleaned.endswith('"'):
                    cleaned = cleaned[1:-1].strip()

                if cleaned and cleaned not in queries:
                    queries.append(cleaned)

            final_queries = queries[:num_queries]
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

            logger.info(
                "multi_query_generation_completed",
                original_query=clean_query,
                generated_queries=final_queries,
                query_count=len(final_queries),
                latency_ms=elapsed_ms,
            )

            return MultiQueryResult(
                original_query=clean_query,
                generated_queries=final_queries,
                query_count=len(final_queries),
                retrieval_latency_ms=elapsed_ms,
            )
        except Exception as e:
            logger.error("multi_query_generation_failed", original_query=clean_query, error=str(e))

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return MultiQueryResult(
            original_query=clean_query,
            generated_queries=[clean_query],
            query_count=1,
            retrieval_latency_ms=elapsed_ms,
        )

    async def retrieve_and_fuse(
        self,
        retriever: Any,
        workspace_id: UUID,
        queries: List[str],
        top_k: int,
        db_session: AsyncSession,
        strategy_name: str = "hybrid",
    ) -> Tuple[List[RetrievedChunk], float]:
        """Executes retrieval across multiple queries and merges candidate lists via RRF."""
        start_time = time.perf_counter()
        if not queries:
            return [], 0.0

        ranking_lists: List[List[RetrievedChunk]] = []

        # Execute retrieval per query
        for q in queries:
            try:
                res = await retriever.retrieve(
                    workspace_id=workspace_id,
                    query=q,
                    top_k=top_k,
                    db_session=db_session,
                )
                if res:
                    ranking_lists.append(res)
            except Exception as ex:
                logger.error("multi_query_retrieval_step_error", query=q, error=str(ex))

        fused = self.fusion.fuse_multiple(ranking_lists, top_k=top_k, strategy_name=strategy_name)
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return fused, elapsed_ms
