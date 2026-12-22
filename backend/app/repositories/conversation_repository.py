from typing import Any, Dict, List, Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.citation import Citation
from app.models.conversation import Conversation
from app.models.message import Message, MessageRole


class ConversationRepository:
    """Database operations for workspace-scoped conversations, messages, and citations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_conversation(
        self, workspace_id: UUID, user_id: UUID, title: Optional[str] = None
    ) -> Conversation:
        conv = Conversation(
            workspace_id=workspace_id,
            user_id=user_id,
            title=title or "New Conversation",
        )
        self.db.add(conv)
        await self.db.commit()
        fetched = await self.get_by_id(conv.id, workspace_id)
        return fetched or conv

    async def list_by_workspace(
        self,
        workspace_id: UUID,
        skip: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.workspace_id == workspace_id)
            .options(selectinload(Conversation.messages).selectinload(Message.citations))
            .order_by(Conversation.updated_at.desc())
        )
        if skip is not None:
            stmt = stmt.offset(skip)
        if limit is not None:
            stmt = stmt.limit(limit)
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_by_id(
        self, conversation_id: UUID, workspace_id: UUID
    ) -> Optional[Conversation]:
        stmt = (
            select(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.workspace_id == workspace_id,
            )
            .options(selectinload(Conversation.messages).selectinload(Message.citations))
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def update_title(
        self, conversation_id: UUID, workspace_id: UUID, title: str
    ) -> Optional[Conversation]:
        conv = await self.get_by_id(conversation_id, workspace_id)
        if not conv:
            return None
        conv.title = title
        await self.db.commit()
        return await self.get_by_id(conversation_id, workspace_id)

    async def delete_conversation(
        self, conversation_id: UUID, workspace_id: UUID
    ) -> bool:
        conv = await self.get_by_id(conversation_id, workspace_id)
        if not conv:
            return False
        await self.db.delete(conv)
        await self.db.commit()
        return True

    async def create_message(
        self,
        conversation_id: UUID,
        role: str,
        content: str,
        retrieval_latency_ms: Optional[float] = 0.0,
        generation_latency_ms: Optional[float] = 0.0,
        total_latency_ms: Optional[float] = 0.0,
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
    ) -> Message:
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            retrieval_latency_ms=retrieval_latency_ms,
            generation_latency_ms=generation_latency_ms,
            total_latency_ms=total_latency_ms,
            llm_provider=llm_provider,
            llm_model=llm_model,
        )
        self.db.add(msg)
        await self.db.commit()
        stmt = select(Message).where(Message.id == msg.id).options(selectinload(Message.citations))
        res = await self.db.execute(stmt)
        return res.scalar_one()

    async def create_citations(
        self, message_id: UUID, citations_data: List[Dict[str, Any]]
    ) -> List[Citation]:
        citations = []
        for c in citations_data:
            doc_id = None
            if c.get("document_id"):
                try:
                    doc_id = UUID(str(c["document_id"]))
                except Exception:
                    doc_id = None

            chunk_id = None
            if c.get("chunk_id"):
                try:
                    chunk_id = UUID(str(c["chunk_id"]))
                except Exception:
                    chunk_id = None

            cit = Citation(
                message_id=message_id,
                document_id=doc_id,
                chunk_id=chunk_id,
                document_name=c.get("document_name", "Document"),
                page_number=c.get("page_number"),
                chunk_index=c.get("chunk_index"),
                score=c.get("score", 0.0),
            )
            self.db.add(cit)
            citations.append(cit)

        if citations:
            await self.db.commit()

        stmt = select(Citation).where(Citation.message_id == message_id).order_by(Citation.created_at)
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_recent_messages(
        self, conversation_id: UUID, limit: int = 10
    ) -> List[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        res = await self.db.execute(stmt)
        messages = list(res.scalars().all())
        return list(reversed(messages))
