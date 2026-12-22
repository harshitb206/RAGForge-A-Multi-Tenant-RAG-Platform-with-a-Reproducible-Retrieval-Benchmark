from typing import List, Optional, Tuple
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceRole
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate, WorkspaceRead


class WorkspaceService:
    def __init__(self, db: AsyncSession):
        self.workspace_repo = WorkspaceRepository(db)

    async def create_workspace(self, req: WorkspaceCreate, current_user: User) -> WorkspaceRead:
        """Creates a workspace owned by the current user."""
        workspace = await self.workspace_repo.create(
            name=req.name,
            description=req.description,
            owner_id=current_user.id,
        )
        return WorkspaceRead(
            id=workspace.id,
            name=workspace.name,
            description=workspace.description,
            owner_id=workspace.owner_id,
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
            role=WorkspaceRole.OWNER,
        )

    async def list_user_workspaces(self, current_user: User) -> List[WorkspaceRead]:
        """Returns only workspaces accessible to current user."""
        records = await self.workspace_repo.list_for_user(current_user.id)
        workspaces = []
        for ws, role in records:
            workspaces.append(
                WorkspaceRead(
                    id=ws.id,
                    name=ws.name,
                    description=ws.description,
                    owner_id=ws.owner_id,
                    created_at=ws.created_at,
                    updated_at=ws.updated_at,
                    role=WorkspaceRole(role),
                )
            )
        return workspaces

    async def get_workspace(self, workspace_id: UUID, current_user: User) -> WorkspaceRead:
        """Fetch workspace details if current user is member/owner."""
        member = await self.workspace_repo.get_member(workspace_id, current_user.id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found or access denied.",
            )

        workspace = await self.workspace_repo.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found.",
            )

        return WorkspaceRead(
            id=workspace.id,
            name=workspace.name,
            description=workspace.description,
            owner_id=workspace.owner_id,
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
            role=WorkspaceRole(member.role),
        )

    async def update_workspace(
        self, workspace_id: UUID, req: WorkspaceUpdate, current_user: User
    ) -> WorkspaceRead:
        """Update workspace details (Owner only)."""
        member = await self.workspace_repo.get_member(workspace_id, current_user.id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found or access denied.",
            )

        if member.role != WorkspaceRole.OWNER.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the workspace owner can modify workspace details.",
            )

        workspace = await self.workspace_repo.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found.",
            )

        updated_ws = await self.workspace_repo.update(
            workspace=workspace,
            name=req.name,
            description=req.description,
        )

        return WorkspaceRead(
            id=updated_ws.id,
            name=updated_ws.name,
            description=updated_ws.description,
            owner_id=updated_ws.owner_id,
            created_at=updated_ws.created_at,
            updated_at=updated_ws.updated_at,
            role=WorkspaceRole.OWNER,
        )

    async def delete_workspace(self, workspace_id: UUID, current_user: User) -> None:
        """Delete workspace (Owner only)."""
        member = await self.workspace_repo.get_member(workspace_id, current_user.id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found or access denied.",
            )

        if member.role != WorkspaceRole.OWNER.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the workspace owner can delete a workspace.",
            )

        workspace = await self.workspace_repo.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found.",
            )

        await self.workspace_repo.delete(workspace)
