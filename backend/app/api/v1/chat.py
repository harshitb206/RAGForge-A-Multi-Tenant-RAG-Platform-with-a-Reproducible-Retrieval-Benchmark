from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["Chat & Conversations"])


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute multi-turn RAG chat message",
    description="Sends user message, retrieves workspace context via dense vector search, includes conversation history, generates answer via configured LLM provider, and returns answer with citations.",
)
async def execute_chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    chat_service = ChatService(db)
    return await chat_service.execute_chat(request, current_user)
