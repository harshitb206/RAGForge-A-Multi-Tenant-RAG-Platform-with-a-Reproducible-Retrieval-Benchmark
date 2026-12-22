import math
from typing import Dict, List, Optional
from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api_key import APIKey
from app.models.conversation import Conversation
from app.models.document import Document
from app.models.feedback import Feedback
from app.models.query_log import QueryLog
from app.models.workspace_member import WorkspaceMember
from app.schemas.analytics import (
    AnalyticsOverview,
    FeedbackAnalytics,
    LatencyAnalytics,
    LatencyStat,
    RetrievalAnalytics,
)


class AnalyticsService:
    """Service computing workspace analytics from actual database records."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_overview(self, workspace_id: UUID) -> AnalyticsOverview:
        # Total queries
        q_stmt = select(func.count(QueryLog.id)).where(QueryLog.workspace_id == workspace_id)
        total_queries = (await self.db.execute(q_stmt)).scalar() or 0

        # Total documents
        d_stmt = select(func.count(Document.id)).where(Document.workspace_id == workspace_id)
        total_documents = (await self.db.execute(d_stmt)).scalar() or 0

        # Total conversations
        c_stmt = select(func.count(Conversation.id)).where(Conversation.workspace_id == workspace_id)
        total_conversations = (await self.db.execute(c_stmt)).scalar() or 0

        # Total users/members in workspace
        u_stmt = select(func.count(WorkspaceMember.id)).where(WorkspaceMember.workspace_id == workspace_id)
        total_users = (await self.db.execute(u_stmt)).scalar() or 1

        # Active API keys
        k_stmt = select(func.count(APIKey.id)).where(
            APIKey.workspace_id == workspace_id, APIKey.is_revoked == False
        )
        active_api_keys = (await self.db.execute(k_stmt)).scalar() or 0

        # Feedback count
        f_stmt = select(func.count(Feedback.id)).where(Feedback.workspace_id == workspace_id)
        total_feedback_count = (await self.db.execute(f_stmt)).scalar() or 0

        # Cache stats from query_logs
        cache_hit_stmt = select(func.count(QueryLog.id)).where(
            QueryLog.workspace_id == workspace_id, QueryLog.cache_hit == True
        )
        cache_hits = (await self.db.execute(cache_hit_stmt)).scalar() or 0
        cache_misses = max(0, total_queries - cache_hits)
        cache_hit_rate = round(cache_hits / total_queries, 4) if total_queries > 0 else 0.0

        return AnalyticsOverview(
            total_queries=total_queries,
            total_documents=total_documents,
            total_conversations=total_conversations,
            total_users=total_users,
            active_api_keys=active_api_keys,
            total_feedback_count=total_feedback_count,
            cache_hits=cache_hits,
            cache_misses=cache_misses,
            cache_hit_rate=cache_hit_rate,
        )

    async def get_retrieval_analytics(self, workspace_id: UUID) -> RetrievalAnalytics:
        stmt = select(QueryLog).where(QueryLog.workspace_id == workspace_id)
        res = await self.db.execute(stmt)
        logs = res.scalars().all()

        dense_c = sum(1 for q in logs if q.retrieval_strategy == "dense")
        bm25_c = sum(1 for q in logs if q.retrieval_strategy == "bm25")
        hybrid_c = sum(1 for q in logs if q.retrieval_strategy == "hybrid")
        adaptive_c = sum(1 for q in logs if getattr(q, "adaptive_enabled", False))
        rerank_c = sum(1 for q in logs if getattr(q, "reranking_enabled", False))
        comp_c = sum(1 for q in logs if getattr(q, "compression_enabled", False))
        verif_c = sum(1 for q in logs if getattr(q, "verification_enabled", False))

        qw_c = sum(1 for q in logs if getattr(q, "query_rewriting_enabled", False))
        qe_c = sum(1 for q in logs if getattr(q, "query_expansion_enabled", False))
        mq_c = sum(1 for q in logs if getattr(q, "multi_query_enabled", False))
        hyde_c = sum(1 for q in logs if getattr(q, "hyde_enabled", False))
        pc_c = sum(1 for q in logs if getattr(q, "parent_child_enabled", False))
        ctx_c = sum(1 for q in logs if getattr(q, "contextual_retrieval_enabled", False))

        return RetrievalAnalytics(
            dense_count=dense_c,
            bm25_count=bm25_c,
            hybrid_count=hybrid_c,
            adaptive_count=adaptive_c,
            reranking_count=rerank_c,
            compression_count=comp_c,
            verification_count=verif_c,
            query_rewriting_count=qw_c,
            query_expansion_count=qe_c,
            multi_query_count=mq_c,
            hyde_count=hyde_c,
            parent_child_count=pc_c,
            contextual_retrieval_count=ctx_c,
        )

    async def get_latency_analytics(self, workspace_id: UUID) -> LatencyAnalytics:
        stmt = select(QueryLog).where(QueryLog.workspace_id == workspace_id)
        res = await self.db.execute(stmt)
        logs = res.scalars().all()

        def compute_stats(stage_name: str, values: List[float]) -> LatencyStat:
            if not values:
                return LatencyStat(stage=stage_name)
            s_vals = sorted(values)
            n = len(s_vals)
            mean_v = sum(s_vals) / n
            median_v = s_vals[n // 2]
            p95_idx = min(int(math.ceil(0.95 * n)) - 1, n - 1)
            p95_v = s_vals[max(0, p95_idx)]
            return LatencyStat(
                stage=stage_name,
                count=n,
                mean_ms=round(mean_v, 2),
                median_ms=round(median_v, 2),
                p50_ms=round(median_v, 2),
                p95_ms=round(p95_v, 2),
                min_ms=round(s_vals[0], 2),
                max_ms=round(s_vals[-1], 2),
            )

        analysis_lats = [getattr(q, "query_analysis_latency_ms", 0.0) or 0.0 for q in logs]
        retrieval_lats = [q.retrieval_latency_ms or 0.0 for q in logs]
        reranking_lats = [q.reranking_latency_ms or 0.0 for q in logs]
        compression_lats = [getattr(q, "compression_latency_ms", 0.0) or 0.0 for q in logs]
        generation_lats = [q.generation_latency_ms or 0.0 for q in logs]
        verification_lats = [getattr(q, "verification_latency_ms", 0.0) or 0.0 for q in logs]
        total_lats = [q.total_latency_ms or 0.0 for q in logs]

        stages = [
            compute_stats("query_analysis", analysis_lats),
            compute_stats("retrieval", retrieval_lats),
            compute_stats("reranking", reranking_lats),
            compute_stats("compression", compression_lats),
            compute_stats("generation", generation_lats),
            compute_stats("verification", verification_lats),
            compute_stats("total", total_lats),
        ]
        return LatencyAnalytics(stages=stages)

    async def get_feedback_analytics(self, workspace_id: UUID) -> FeedbackAnalytics:
        stmt = select(Feedback).where(Feedback.workspace_id == workspace_id)
        res = await self.db.execute(stmt)
        entries = res.scalars().all()

        pos_c = sum(1 for f in entries if f.rating in ["positive", "thumbs_up"])
        neg_c = sum(1 for f in entries if f.rating in ["negative", "thumbs_down"])
        total = len(entries)
        rate = round(pos_c / total, 4) if total > 0 else 0.0

        reasons: Dict[str, int] = {}
        for f in entries:
            if f.reason:
                reasons[f.reason] = reasons.get(f.reason, 0) + 1

        return FeedbackAnalytics(
            positive_count=pos_c,
            negative_count=neg_c,
            feedback_rate=rate,
            reason_breakdown=reasons,
        )
