from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.rag.adaptive.types import AdaptiveMetadata
from app.rag.compression.types import CompressionMetadata
from app.rag.verification.types import VerificationMetadata


class ConversationCreate(BaseModel):
    workspace_id: UUID
    title: Optional[str] = Field(None, max_length=255)


class ConversationUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)

    @field_validator("title")
    @classmethod
    def validate_title_not_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Conversation title cannot be empty.")
        return cleaned


class CitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    message_id: UUID
    document_id: Optional[UUID] = None
    chunk_id: Optional[UUID] = None
    document_name: str
    page_number: Optional[int] = None
    chunk_index: Optional[int] = None
    score: Optional[float] = 0.0
    rerank_score: Optional[float] = None
    rerank_rank: Optional[int] = None
    created_at: datetime


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: str
    content: str
    created_at: datetime
    retrieval_latency_ms: Optional[float] = 0.0
    reranking_latency_ms: Optional[float] = 0.0
    generation_latency_ms: Optional[float] = 0.0
    total_latency_ms: Optional[float] = 0.0
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    retrieval_strategy: Optional[str] = "dense"
    reranking_enabled: Optional[bool] = False
    adaptive_enabled: Optional[bool] = False
    adaptive: Optional[AdaptiveMetadata] = None
    query_analysis_latency_ms: Optional[float] = 0.0
    compression_enabled: Optional[bool] = False
    compression: Optional[CompressionMetadata] = None
    compression_latency_ms: Optional[float] = 0.0
    verification_enabled: Optional[bool] = False
    verification: Optional[VerificationMetadata] = None
    verification_latency_ms: Optional[float] = 0.0
    verification_retry_triggered: Optional[bool] = False
    advanced_enabled: Optional[bool] = False
    advanced: Optional[Any] = None
    transformation_latency_ms: Optional[float] = 0.0
    citations: List[CitationResponse] = []


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    user_id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = []


class ConversationListResponse(BaseModel):
    conversations: List[ConversationResponse]
    total: int


class ChatRequest(BaseModel):
    workspace_id: UUID
    conversation_id: UUID
    message: str = Field(..., min_length=1, max_length=4000)
    retrieval_strategy: Optional[str] = Field(default=None, description="Retrieval strategy: 'dense', 'bm25', 'hybrid'")
    reranking_enabled: Optional[bool] = Field(default=None, description="Enable/disable second-stage reranking.")
    adaptive_enabled: Optional[bool] = Field(default=None, description="Enable adaptive RAG routing layer.")
    compression_enabled: Optional[bool] = Field(default=None, description="Enable context compression.")
    verification_enabled: Optional[bool] = Field(default=None, description="Enable answer verification.")
    advanced_rag: Optional[Any] = Field(default=None, description="Phase 12 Advanced RAG configuration overrides.")

    @field_validator("message")
    @classmethod
    def validate_message_not_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Chat message cannot be empty or whitespace only.")
        return cleaned


class ChatResponse(BaseModel):
    conversation_id: UUID
    user_message: MessageResponse
    assistant_message: MessageResponse


