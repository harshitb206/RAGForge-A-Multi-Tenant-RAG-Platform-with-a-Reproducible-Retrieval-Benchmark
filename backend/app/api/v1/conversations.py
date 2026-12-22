from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import (
    ConversationCreate,
    ConversationListResponse,
    ConversationResponse,
    ConversationUpdate,
)
from app.services.chat_service import ChatService

router = APIRouter(prefix="/conversations", tags=["Chat & Conversations"])


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new workspace conversation",
)
async def create_conversation(
    payload: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationResponse:
    chat_service = ChatService(db)
    return await chat_service.create_conversation(
        workspace_id=payload.workspace_id,
        current_user=current_user,
        title=payload.title,
    )


@router.get(
    "",
    response_model=ConversationListResponse,
    status_code=status.HTTP_200_OK,
    summary="List workspace conversations",
)
async def list_conversations(
    workspace_id: UUID = Query(..., description="Workspace ID"),
    skip: Optional[int] = Query(None, ge=0, description="Offset for pagination"),
    limit: Optional[int] = Query(None, ge=1, le=500, description="Limit for pagination"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationListResponse:
    chat_service = ChatService(db)
    return await chat_service.list_conversations(
        workspace_id=workspace_id,
        current_user=current_user,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a conversation with messages and citations",
)
async def get_conversation(
    conversation_id: UUID,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationResponse:
    chat_service = ChatService(db)
    return await chat_service.get_conversation(
        conversation_id=conversation_id,
        workspace_id=workspace_id,
        current_user=current_user,
    )


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
    status_code=status.HTTP_200_OK,
    summary="Rename conversation title",
)
async def update_conversation(
    conversation_id: UUID,
    payload: ConversationUpdate,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationResponse:
    chat_service = ChatService(db)
    return await chat_service.update_conversation(
        conversation_id=conversation_id,
        workspace_id=workspace_id,
        title=payload.title,
        current_user=current_user,
    )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete conversation",
)
async def delete_conversation(
    conversation_id: UUID,
    workspace_id: UUID = Query(..., description="Workspace ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    chat_service = ChatService(db)
    await chat_service.delete_conversation(
        conversation_id=conversation_id,
        workspace_id=workspace_id,
        current_user=current_user,
    )
