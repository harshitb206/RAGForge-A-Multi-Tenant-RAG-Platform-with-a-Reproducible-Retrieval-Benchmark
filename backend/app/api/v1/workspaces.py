from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate, WorkspaceRead
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


@router.post("", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    req: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Creates a workspace owned by the authenticated user."""
    workspace_service = WorkspaceService(db)
    return await workspace_service.create_workspace(req, current_user)


@router.get("", response_model=List[WorkspaceRead])
async def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists all workspaces accessible to current user."""
    workspace_service = WorkspaceService(db)
    return await workspace_service.list_user_workspaces(current_user)


@router.get("/{workspace_id}", response_model=WorkspaceRead)
async def get_workspace(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets details for a single workspace if user is member/owner."""
    workspace_service = WorkspaceService(db)
    return await workspace_service.get_workspace(workspace_id, current_user)


@router.patch("/{workspace_id}", response_model=WorkspaceRead)
async def update_workspace(
    workspace_id: UUID,
    req: WorkspaceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Updates workspace details (Workspace Owner only)."""
    workspace_service = WorkspaceService(db)
    return await workspace_service.update_workspace(workspace_id, req, current_user)


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Deletes workspace (Workspace Owner only)."""
    workspace_service = WorkspaceService(db)
    await workspace_service.delete_workspace(workspace_id, current_user)
    return None
