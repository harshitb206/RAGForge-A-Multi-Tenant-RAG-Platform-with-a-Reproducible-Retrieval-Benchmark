from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class SavedSearchCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    query: str = Field(..., min_length=1, max_length=1000)
    retrieval_strategy: Optional[str] = Field(default="hybrid")
    reranking_enabled: Optional[bool] = Field(default=False)
    compression_enabled: Optional[bool] = Field(default=False)
    verification_enabled: Optional[bool] = Field(default=False)
    advanced_rag_config: Optional[Dict[str, Any]] = Field(default=None)
    collection_id: Optional[UUID] = Field(default=None)


class SavedSearchUpdate(BaseModel):
    name: Optional[str] = Field(default=None)
    query: Optional[str] = Field(default=None)
    retrieval_strategy: Optional[str] = Field(default=None)
    reranking_enabled: Optional[bool] = Field(default=None)
    compression_enabled: Optional[bool] = Field(default=None)
    verification_enabled: Optional[bool] = Field(default=None)
    advanced_rag_config: Optional[Dict[str, Any]] = Field(default=None)
    collection_id: Optional[UUID] = Field(default=None)


class SavedSearchRead(BaseModel):
    id: UUID
    workspace_id: UUID
    user_id: UUID
    name: str
    query: str
    retrieval_strategy: str
    reranking_enabled: bool
    compression_enabled: bool
    verification_enabled: bool
    advanced_rag_config: Optional[Dict[str, Any]] = None
    collection_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
