from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.api_key import APIKey
from app.models.user import User
from app.schemas.api_key import APIKeyCreate, APIKeyCreateResponse, APIKeyRead


class APIKeyService:
    """Service managing workspace API Keys."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_key(
        self, req: APIKeyCreate, user_id: UUID
    ) -> APIKeyCreateResponse:
        """Generates a cryptographically random secret key, hashes it, and stores it securely."""
        ws_id = req.workspace_id
        if not ws_id:
            from app.models.workspace_member import WorkspaceMember
            stmt = select(WorkspaceMember.workspace_id).where(WorkspaceMember.user_id == user_id)
            res = await self.db.execute(stmt)
            ws_id = res.scalar_one_or_none()
            if not ws_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No workspace found for user.")

        raw_secret = secrets.token_hex(16)
        prefix = getattr(settings, "API_KEY_PREFIX", "rf_live_")
        full_key = f"{prefix}{raw_secret}"
        key_hash = hashlib.sha256(full_key.encode("utf-8")).hexdigest()

        expires_at = None
        if req.expires_in_days:
            expires_at = datetime.now(timezone.utc) + timedelta(days=req.expires_in_days)

        api_key = APIKey(
            workspace_id=ws_id,
            user_id=user_id,
            name=req.name,
            key_prefix=full_key[:12],
            key_hash=key_hash,
            is_revoked=False,
            expires_at=expires_at,
        )
        self.db.add(api_key)
        await self.db.commit()
        await self.db.refresh(api_key)

        res_data = APIKeyRead.model_validate(api_key).model_dump()
        res_data["plaintext_key"] = full_key
        return APIKeyCreateResponse(**res_data)

    async def list_keys(self, user_id: UUID) -> List[APIKeyRead]:
        """Lists API keys owned by current user without exposing secret keys."""
        stmt = (
            select(APIKey)
            .where(APIKey.user_id == user_id)
            .order_by(APIKey.created_at.desc())
        )
        res = await self.db.execute(stmt)
        keys = res.scalars().all()
        return [APIKeyRead.model_validate(k) for k in keys]

    async def revoke_key(self, key_id: UUID, user_id: UUID) -> None:
        """Revokes an API key owned by current user."""
        stmt = select(APIKey).where(APIKey.id == key_id, APIKey.user_id == user_id)
        res = await self.db.execute(stmt)
        key = res.scalar_one_or_none()
        if not key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API Key not found or access denied.",
            )

        key.is_revoked = True
        await self.db.commit()
