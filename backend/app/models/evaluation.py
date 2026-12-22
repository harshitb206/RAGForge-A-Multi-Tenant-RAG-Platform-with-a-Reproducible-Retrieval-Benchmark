import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.workspace import Workspace


class EvaluationDataset(Base):
    __tablename__ = "evaluation_datasets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    workspace: Mapped["Workspace"] = relationship("Workspace")
    questions: Mapped[List["EvaluationQuestion"]] = relationship(
        "EvaluationQuestion", back_populates="dataset", cascade="all, delete-orphan"
    )
    runs: Mapped[List["EvaluationRun"]] = relationship(
        "EvaluationRun", back_populates="dataset", cascade="all, delete-orphan"
    )


class EvaluationQuestion(Base):
    __tablename__ = "evaluation_questions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    expected_query_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    dataset: Mapped["EvaluationDataset"] = relationship(
        "EvaluationDataset", back_populates="questions"
    )
    ground_truth: Mapped[Optional["EvaluationGroundTruth"]] = relationship(
        "EvaluationGroundTruth", back_populates="question", uselist=False, cascade="all, delete-orphan"
    )


class EvaluationGroundTruth(Base):
    __tablename__ = "evaluation_ground_truths"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_questions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    ground_truth_chunk_ids: Mapped[dict] = mapped_column(JSON, nullable=False, default=list)
    ground_truth_document_ids: Mapped[dict] = mapped_column(JSON, nullable=False, default=list)
    ground_truth_text_snippets: Mapped[dict] = mapped_column(JSON, nullable=False, default=list)
    expected_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    relevance_grades: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    question: Mapped["EvaluationQuestion"] = relationship(
        "EvaluationQuestion", back_populates="ground_truth"
    )


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="PENDING", index=True
    )
    config_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    models_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    reproducibility_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    progress_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    summary_metrics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    workspace: Mapped["Workspace"] = relationship("Workspace")
    dataset: Mapped["EvaluationDataset"] = relationship("EvaluationDataset", back_populates="runs")
    results: Mapped[List["EvaluationResult"]] = relationship(
        "EvaluationResult", back_populates="run", cascade="all, delete-orphan"
    )


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    matching_method: Mapped[str] = mapped_column(String(50), nullable=False, default="chunk_id")
    retrieval_metrics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    faithfulness_metrics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    answer_relevance_metrics: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    stage_latencies: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    total_latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    retrieved_chunks_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False, default=list)
    generated_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_failed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    error_details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    run: Mapped["EvaluationRun"] = relationship("EvaluationRun", back_populates="results")
    question: Mapped["EvaluationQuestion"] = relationship("EvaluationQuestion")
