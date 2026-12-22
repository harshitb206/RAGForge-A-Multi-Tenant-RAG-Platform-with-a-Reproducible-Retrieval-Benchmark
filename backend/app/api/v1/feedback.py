from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.feedback import FeedbackCreate, FeedbackRead
from app.services.feedback_service import FeedbackService
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces/{workspace_id}/feedback", tags=["Answer Feedback"])


@router.post("", response_model=FeedbackRead, status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    workspace_id: UUID,
    req: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submits thumbs-up / thumbs-down user feedback with optional text rating."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = FeedbackService(db)
    return await service.submit_feedback(req, workspace_id, current_user)


@router.get("", response_model=List[FeedbackRead])
async def list_feedback(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists feedback entries for a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = FeedbackService(db)
    return await service.list_feedback(workspace_id)
