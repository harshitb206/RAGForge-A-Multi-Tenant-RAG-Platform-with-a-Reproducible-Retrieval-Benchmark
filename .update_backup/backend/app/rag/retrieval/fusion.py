from typing import Dict, List, Optional
from app.core.config import settings
from app.core.logging import logger
from app.rag.retrieval.types import RetrievedChunk


class ReciprocalRankFusion:
    r"""Combines dense vector search and BM25 lexical search results using Reciprocal Rank Fusion (RRF).

    Formula: RRF(d) = \sum w_i \frac{1}{k + rank_i(d)}, with default k = 60 and w_i = 1.

    ``dense_weight`` / ``bm25_weight`` scale each retriever's contribution (default 1.0 each,
    which is plain RRF). They apply to ``fuse``; ``fuse_multiple`` is unweighted.
    """

    def __init__(
        self,
        k: int = settings.RRF_K,
        dense_weight: float = settings.RRF_DENSE_WEIGHT,
        bm25_weight: float = settings.RRF_BM25_WEIGHT,
    ):
        self.k = k
        self.dense_weight = dense_weight
        self.bm25_weight = bm25_weight

    def fuse(
        self,
        dense_results: List[RetrievedChunk],
        bm25_results: List[RetrievedChunk],
        top_k: int = 5,
    ) -> List[RetrievedChunk]:
        """Merges and ranks dense and BM25 retrieval results using RRF."""
        if not dense_results and not bm25_results:
            return []

        rrf_scores: Dict[str, float] = {}
        dense_ranks: Dict[str, int] = {}
        bm25_ranks: Dict[str, int] = {}
        chunk_map: Dict[str, RetrievedChunk] = {}

        # 1. Process Dense Ranks
        for rank, chunk in enumerate(dense_results, start=1):
            cid = chunk.chunk_id
            dense_ranks[cid] = rank
            chunk_map[cid] = chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + self.dense_weight / (self.k + rank)

        # 2. Process BM25 Ranks
        for rank, chunk in enumerate(bm25_results, start=1):
            cid = chunk.chunk_id
            bm25_ranks[cid] = rank
            if cid not in chunk_map:
                chunk_map[cid] = chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + self.bm25_weight / (self.k + rank)

        # 3. Sort by RRF score descending
        sorted_cids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)

        # 4. Construct fused RetrievedChunk objects
        fused_chunks: List[RetrievedChunk] = []
        for cid in sorted_cids[:top_k]:
            base_chunk = chunk_map[cid]
            final_score = round(rrf_scores[cid], 6)

            fused_chunk = RetrievedChunk(
                chunk_id=base_chunk.chunk_id,
                document_id=base_chunk.document_id,
                document_name=base_chunk.document_name,
                content=base_chunk.content,
                page_number=base_chunk.page_number,
                chunk_index=base_chunk.chunk_index,
                score=final_score,
                retrieval_strategy="hybrid",
                dense_rank=dense_ranks.get(cid),
                bm25_rank=bm25_ranks.get(cid),
                rrf_score=final_score,
            )
            fused_chunks.append(fused_chunk)

        logger.info(
            "rrf_fusion_completed",
            dense_count=len(dense_results),
            bm25_count=len(bm25_results),
            fused_count=len(fused_chunks),
            k=self.k,
        )

        return fused_chunks

    def fuse_multiple(
        self,
        ranking_lists: List[List[RetrievedChunk]],
        top_k: int = 5,
        strategy_name: str = "hybrid",
    ) -> List[RetrievedChunk]:
        """Merges and ranks multiple arbitrary candidate ranking lists using RRF."""
        valid_lists = [rl for rl in ranking_lists if rl]
        if not valid_lists:
            return []

        rrf_scores: Dict[str, float] = {}
        chunk_map: Dict[str, RetrievedChunk] = {}

        for rlist in valid_lists:
            for rank, chunk in enumerate(rlist, start=1):
                cid = chunk.chunk_id
                if cid not in chunk_map:
                    chunk_map[cid] = chunk
                rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (self.k + rank))

        sorted_cids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)

        fused_chunks: List[RetrievedChunk] = []
        for cid in sorted_cids[:top_k]:
            base_chunk = chunk_map[cid]
            final_score = round(rrf_scores[cid], 6)

            fused_chunk = RetrievedChunk(
                chunk_id=base_chunk.chunk_id,
                document_id=base_chunk.document_id,
                document_name=base_chunk.document_name,
                content=base_chunk.content,
                page_number=base_chunk.page_number,
                chunk_index=base_chunk.chunk_index,
                score=final_score,
                retrieval_strategy=strategy_name,
                rrf_score=final_score,
            )
            fused_chunks.append(fused_chunk)

        return fused_chunks
