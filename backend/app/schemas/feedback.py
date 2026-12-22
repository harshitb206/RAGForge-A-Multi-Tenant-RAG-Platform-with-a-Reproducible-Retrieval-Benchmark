from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class FeedbackCreate(BaseModel):
    query_log_id: Optional[UUID] = Field(default=None)
    conversation_id: Optional[UUID] = Field(default=None)
    message_id: Optional[UUID] = Field(default=None)
    rating: str = Field(..., description="Rating: 'positive', 'negative', 'thumbs_up', 'thumbs_down'")
    reason: Optional[str] = Field(default=None, description="Category reason (e.g., 'Incorrect answer', 'Missing information', 'Wrong citation')")
    comment: Optional[str] = Field(default=None, description="Optional text feedback")


class FeedbackRead(BaseModel):
    id: UUID
    workspace_id: UUID
    user_id: UUID
    query_log_id: Optional[UUID] = None
    conversation_id: Optional[UUID] = None
    message_id: Optional[UUID] = None
    rating: str
    reason: Optional[str] = None
    comment: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
