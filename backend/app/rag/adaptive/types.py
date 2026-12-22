from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class QueryType(str, Enum):
    KEYWORD = "keyword"
    SEMANTIC = "semantic"
    HYBRID = "hybrid"
    AMBIGUOUS = "ambiguous"


class QueryAnalysis(BaseModel):
    query: str
    query_type: QueryType
    token_count: int
    keyword_score: float = Field(ge=0.0, le=1.0)
    semantic_score: float = Field(ge=0.0, le=1.0)
    ambiguity_score: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    signals: List[str] = Field(default_factory=list)


class RetrievalPlan(BaseModel):
    strategy: str  # "dense", "bm25", "hybrid"
    candidate_top_k: int
    final_top_k: int
    reranking_enabled: bool
    reason: str
    confidence: float
    query_type: QueryType


class AdaptiveMetadata(BaseModel):
    query_type: str
    confidence: float
    selected_strategy: str
    reason: str
    candidate_top_k: int
    final_top_k: int
    signals: List[str] = Field(default_factory=list)
