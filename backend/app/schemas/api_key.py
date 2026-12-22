from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class APIKeyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Friendly name for the API key.")
    workspace_id: Optional[UUID] = Field(default=None, description="Workspace ID to scope API key.")
    expires_in_days: Optional[int] = Field(default=None, ge=1, le=365, description="Expiration in days (optional).")


class APIKeyRead(BaseModel):
    id: UUID
    workspace_id: UUID
    user_id: UUID
    name: str
    key_prefix: str
    is_revoked: bool
    expires_at: Optional[datetime] = None
    created_at: datetime
    last_used_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class APIKeyCreateResponse(APIKeyRead):
    plaintext_key: str = Field(..., description="Cryptographically secure secret key. Displayed ONLY once at creation.")
