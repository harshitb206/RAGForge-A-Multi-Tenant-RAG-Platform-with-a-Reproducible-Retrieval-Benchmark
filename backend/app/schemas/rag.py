from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from app.rag.adaptive.types import AdaptiveMetadata
from app.rag.compression.types import CompressionMetadata
from app.rag.verification.types import VerificationMetadata


class RAGQueryRequest(BaseModel):
    workspace_id: UUID
    query: str = Field(..., min_length=1, max_length=1000, description="User question for RAG retrieval.")
    top_k: Optional[int] = Field(default=5, ge=1, le=10, description="Number of top chunks to retrieve.")
    retrieval_strategy: Optional[str] = Field(default=None, description="Retrieval strategy: 'dense', 'bm25', 'hybrid'")
    reranking_enabled: Optional[bool] = Field(default=None, description="Enable/disable second-stage reranking.")
    adaptive_enabled: Optional[bool] = Field(default=None, description="Enable adaptive RAG routing layer.")
    compression_enabled: Optional[bool] = Field(default=None, description="Enable context compression.")
    verification_enabled: Optional[bool] = Field(default=None, description="Enable answer verification.")
    advanced_rag: Optional[Any] = Field(default=None, description="Phase 12 Advanced RAG configuration overrides.")
    collection_id: Optional[UUID] = Field(default=None, description="Filter retrieval to documents in collection.")
    experiment_id: Optional[UUID] = Field(default=None, description="Experiment run ID tracking.")

    @field_validator("query")
    @classmethod
    def validate_query(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Query cannot be empty or whitespace only.")
        return cleaned


class SourceMetadata(BaseModel):
    document_id: UUID
    document_name: str
    chunk_id: Optional[str] = None
    chunk_index: int
    page_number: int
    score: float
    retrieval_strategy: Optional[str] = "dense"
    rerank_score: Optional[float] = None
    rerank_rank: Optional[int] = None


class RetrievalMetrics(BaseModel):
    top_k: int
    returned_chunks: int
    retrieval_latency_ms: float
    retrieval_strategy: str = "dense"
    reranking_enabled: bool = False
    reranker_provider: Optional[str] = None
    reranker_model: Optional[str] = None
    reranking_latency_ms: float = 0.0
    candidate_chunks: int = 0
    reranked_chunks: int = 0
    adaptive_enabled: bool = False
    adaptive: Optional[AdaptiveMetadata] = None
    query_analysis_latency_ms: float = 0.0
    compression_enabled: bool = False
    compression: Optional[CompressionMetadata] = None
    compression_latency_ms: float = 0.0
    verification_enabled: bool = False
    verification: Optional[VerificationMetadata] = None
    verification_latency_ms: float = 0.0
    verification_retry_triggered: bool = False
    advanced_enabled: bool = False
    advanced: Optional[Any] = None
    transformation_latency_ms: float = 0.0


class GenerationMetrics(BaseModel):
    provider: str
    model: str
    generation_latency_ms: float


class RAGQueryResponse(BaseModel):
    answer: str
    sources: List[SourceMetadata]
    retrieval: RetrievalMetrics
    generation: GenerationMetrics
    total_latency_ms: float
    retrieval_strategy: str = "dense"
    reranking_enabled: bool = False
    reranking_latency_ms: float = 0.0
    adaptive_enabled: bool = False
    adaptive: Optional[AdaptiveMetadata] = None
    query_analysis_latency_ms: float = 0.0
    compression_enabled: bool = False
    compression: Optional[CompressionMetadata] = None
    compression_latency_ms: float = 0.0
    verification_enabled: bool = False
    verification: Optional[VerificationMetadata] = None
    verification_latency_ms: float = 0.0
    verification_retry_triggered: bool = False
    advanced_enabled: bool = False
    advanced: Optional[Any] = None
    performance_trace: Optional[Dict[str, float]] = None


