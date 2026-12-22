from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.models.document import DocumentStatus, FileType


class ChunkSummaryRead(BaseModel):
    id: UUID
    chunk_index: int
    character_count: int
    token_count: Optional[int] = 0
    page_number: Optional[int] = 1
    content: str
    metadata_json: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class DocumentRead(BaseModel):
    id: UUID
    workspace_id: UUID
    uploaded_by: UUID
    filename: str
    original_filename: str
    file_type: FileType
    mime_type: str
    file_size: int
    status: DocumentStatus
    error_message: Optional[str] = None
    page_count: Optional[int] = 0
    character_count: Optional[int] = 0
    chunk_count: Optional[int] = 0
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class DocumentDetailRead(DocumentRead):
    chunks: List[ChunkSummaryRead] = []

    model_config = ConfigDict(from_attributes=True)
