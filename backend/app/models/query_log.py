import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.workspace import Workspace


class QueryLog(Base):
    __tablename__ = "query_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    query: Mapped[str] = mapped_column(Text, nullable=False)
    top_k: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    retrieved_chunks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    retrieval_latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    generation_latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    llm_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False)
    retrieval_strategy: Mapped[str] = mapped_column(
        String(50), nullable=False, default="dense", index=True
    )
    reranking_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    reranker_provider: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    reranker_model: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    reranking_latency_ms: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    adaptive_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    adaptive_query_type: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    adaptive_confidence: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    adaptive_strategy: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    adaptive_reason: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    query_analysis_latency_ms: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    compression_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    original_context_chars: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    compressed_context_chars: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    compression_ratio: Mapped[float] = mapped_column(
        Float, nullable=False, default=1.0
    )
    compression_latency_ms: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    original_chunk_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    retained_chunk_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    verification_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    verification_verified: Mapped[Optional[bool]] = mapped_column(
        Boolean, nullable=True
    )
    verification_confidence: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    supported_claim_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    partially_supported_claim_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    unsupported_claim_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    verification_latency_ms: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    verification_retry_attempted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    verification_retry_succeeded: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    advanced_rag_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    query_rewriting_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    rewritten_query: Mapped[Optional[str]] = mapped_column(
        String(1000), nullable=True
    )
    query_expansion_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    expanded_queries: Mapped[Optional[dict]] = mapped_column(
        JSON, nullable=True
    )
    multi_query_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    multi_query_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, default=0
    )
    hyde_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    hyde_document: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    parent_child_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    contextual_retrieval_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    transformation_latency_ms: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True, default=0.0
    )
    experiment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    cache_hit: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    cache_type: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, default="miss"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True, nullable=False
    )

    workspace: Mapped["Workspace"] = relationship("Workspace", back_populates="query_logs")
    user: Mapped["User"] = relationship("User")
