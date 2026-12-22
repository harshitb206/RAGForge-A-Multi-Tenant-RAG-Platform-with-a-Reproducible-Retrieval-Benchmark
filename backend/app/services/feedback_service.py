from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.conversation import Conversation
from app.models.feedback import Feedback
from app.models.message import Message
from app.models.query_log import QueryLog
from app.models.user import User
from app.schemas.feedback import FeedbackCreate, FeedbackRead


class FeedbackService:
    """Service managing Answer Feedback."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def submit_feedback(
        self, req: FeedbackCreate, workspace_id: UUID, current_user: User
    ) -> FeedbackRead:
        # Validate workspace ownership for query_log_id, conversation_id, message_id if provided
        if req.query_log_id:
            stmt = select(QueryLog).where(
                QueryLog.id == req.query_log_id, QueryLog.workspace_id == workspace_id
            )
            res = await self.db.execute(stmt)
            if not res.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Query log reference does not belong to current workspace.",
                )

        if req.conversation_id:
            stmt = select(Conversation).where(
                Conversation.id == req.conversation_id, Conversation.workspace_id == workspace_id
            )
            res = await self.db.execute(stmt)
            if not res.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Conversation reference does not belong to current workspace.",
                )

        if req.message_id:
            stmt = (
                select(Message)
                .join(Conversation, Message.conversation_id == Conversation.id)
                .where(Message.id == req.message_id, Conversation.workspace_id == workspace_id)
            )
            res = await self.db.execute(stmt)
            msg = res.scalar_one_or_none()
            if not msg:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Message reference does not belong to current workspace.",
                )

        feedback = Feedback(
            workspace_id=workspace_id,
            user_id=current_user.id,
            query_log_id=req.query_log_id,
            conversation_id=req.conversation_id,
            message_id=req.message_id,
            rating=req.rating,
            reason=req.reason,
            comment=req.comment,
        )
        self.db.add(feedback)
        await self.db.commit()
        await self.db.refresh(feedback)
        return FeedbackRead.model_validate(feedback)

    async def list_feedback(
        self, workspace_id: UUID, limit: int = 50, offset: int = 0
    ) -> List[FeedbackRead]:
        stmt = (
            select(Feedback)
            .where(Feedback.workspace_id == workspace_id)
            .order_by(Feedback.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        res = await self.db.execute(stmt)
        entries = res.scalars().all()
        return [FeedbackRead.model_validate(f) for f in entries]
