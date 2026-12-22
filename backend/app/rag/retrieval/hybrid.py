import time
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.rag.retrieval.bm25 import BM25Retriever
from app.rag.retrieval.dense import DenseRetriever
from app.rag.retrieval.fusion import ReciprocalRankFusion
from app.rag.retrieval.types import RetrievedChunk


class HybridRetriever:
    """Hybrid retriever combining dense vector search and BM25 lexical search using RRF."""

    def __init__(
        self,
        dense_retriever: Optional[DenseRetriever] = None,
        bm25_retriever: Optional[BM25Retriever] = None,
        rrf_fusion: Optional[ReciprocalRankFusion] = None,
        fetch_k: Optional[int] = None,
    ):
        self.dense_retriever = dense_retriever or DenseRetriever()
        self.bm25_retriever = bm25_retriever or BM25Retriever()
        self.rrf_fusion = rrf_fusion or ReciprocalRankFusion(
            k=settings.HYBRID_RRF_K,
            dense_weight=settings.RRF_DENSE_WEIGHT,
            bm25_weight=settings.RRF_BM25_WEIGHT,
        )
        self.fetch_k = settings.HYBRID_FETCH_K if fetch_k is None else fetch_k
        self.last_dense_latency_ms = 0.0
        self.last_embedding_latency_ms = 0.0
        self.last_bm25_latency_ms = 0.0
        self.last_fusion_latency_ms = 0.0

    @staticmethod
    def fetch_depth(top_k: int, fetch_k: int = 0) -> int:
        """How many candidates each retriever contributes to fusion.

        fetch_k > 0 fixes the depth (never below top_k); 0 keeps the original max(2 * top_k, HYBRID_DENSE_TOP_K).
        """
        return max(top_k, fetch_k) if fetch_k > 0 else max(top_k * 2, settings.HYBRID_DENSE_TOP_K)

    async def retrieve(
        self,
        workspace_id: UUID,
        query: str,
        top_k: int = 5,
        db_session: Optional[AsyncSession] = None,
    ) -> List[RetrievedChunk]:
        """Executes dense and BM25 search, then fuses results using Reciprocal Rank Fusion."""
        if not query.strip():
            return []

        fetch_top_k = self.fetch_depth(top_k, self.fetch_k)

        # 1. Execute Dense Retrieval
        t_dense0 = time.perf_counter()
        dense_results = await self.dense_retriever.retrieve(
            workspace_id=workspace_id,
            query=query,
            top_k=fetch_top_k,
            db_session=db_session,
        )
        self.last_dense_latency_ms = (time.perf_counter() - t_dense0) * 1000.0
        self.last_embedding_latency_ms = getattr(self.dense_retriever, "last_embedding_latency_ms", 0.0)

        # 2. Execute BM25 Retrieval
        t_bm250 = time.perf_counter()
        bm25_results = await self.bm25_retriever.retrieve(
            workspace_id=workspace_id,
            query=query,
            top_k=fetch_top_k,
            db_session=db_session,
        )
        self.last_bm25_latency_ms = (time.perf_counter() - t_bm250) * 1000.0

        # 3. Combine with RRF Fusion
        t_fusion0 = time.perf_counter()
        fused_results = self.rrf_fusion.fuse(
            dense_results=dense_results,
            bm25_results=bm25_results,
            top_k=top_k,
        )
        self.last_fusion_latency_ms = (time.perf_counter() - t_fusion0) * 1000.0

        logger.info(
            "hybrid_retrieval_completed",
            workspace_id=str(workspace_id),
            dense_count=len(dense_results),
            bm25_count=len(bm25_results),
            fused_count=len(fused_results),
            top_k=top_k,
        )

        return fused_results
