from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AnalyticsOverview(BaseModel):
    total_queries: int = 0
    total_documents: int = 0
    total_conversations: int = 0
    total_users: int = 0
    active_api_keys: int = 0
    total_feedback_count: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    cache_hit_rate: float = 0.0


class RetrievalAnalytics(BaseModel):
    dense_count: int = 0
    bm25_count: int = 0
    hybrid_count: int = 0
    adaptive_count: int = 0
    reranking_count: int = 0
    compression_count: int = 0
    verification_count: int = 0
    query_rewriting_count: int = 0
    query_expansion_count: int = 0
    multi_query_count: int = 0
    hyde_count: int = 0
    parent_child_count: int = 0
    contextual_retrieval_count: int = 0


class LatencyStat(BaseModel):
    stage: str
    count: int = 0
    mean_ms: float = 0.0
    median_ms: float = 0.0
    p50_ms: float = 0.0
    p95_ms: float = 0.0
    min_ms: float = 0.0
    max_ms: float = 0.0


class LatencyAnalytics(BaseModel):
    stages: List[LatencyStat] = Field(default_factory=list)


class FeedbackAnalytics(BaseModel):
    positive_count: int = 0
    negative_count: int = 0
    feedback_rate: float = 0.0
    reason_breakdown: Dict[str, int] = Field(default_factory=dict)
