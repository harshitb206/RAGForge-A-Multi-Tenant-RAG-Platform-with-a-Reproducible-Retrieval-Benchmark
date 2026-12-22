from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class CollectionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Collection name.")
    description: Optional[str] = Field(default=None, description="Optional collection description.")


class CollectionUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None)


class CollectionRead(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    document_count: int = 0

    class Config:
        from_attributes = True


class CollectionDocumentAssign(BaseModel):
    document_ids: List[UUID] = Field(..., description="List of document IDs to assign/unassign.")
