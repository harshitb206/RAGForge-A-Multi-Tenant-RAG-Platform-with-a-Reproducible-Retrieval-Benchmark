from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember, WorkspaceRole


class WorkspaceRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, name: str, description: Optional[str], owner_id: UUID) -> Workspace:
        """Creates a new workspace and automatically adds owner as WorkspaceMember with OWNER role."""
        workspace = Workspace(
            name=name.strip(),
            description=description.strip() if description else None,
            owner_id=owner_id,
        )
        self.db.add(workspace)
        await self.db.flush()

        # Auto-create WorkspaceMember with role OWNER
        owner_member = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=owner_id,
            role=WorkspaceRole.OWNER.value,
        )
        self.db.add(owner_member)

        await self.db.commit()
        await self.db.refresh(workspace)
        return workspace

    async def get_by_id(self, workspace_id: UUID) -> Optional[Workspace]:
        """Fetch workspace by ID."""
        result = await self.db.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        return result.scalar_one_or_none()

    async def get_member(self, workspace_id: UUID, user_id: UUID) -> Optional[WorkspaceMember]:
        """Check if a user is a member of a specific workspace."""
        result = await self.db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: UUID) -> List[Tuple[Workspace, str]]:
        """List all workspaces where the user is an OWNER or MEMBER."""
        query = (
            select(Workspace, WorkspaceMember.role)
            .join(WorkspaceMember, Workspace.id == WorkspaceMember.workspace_id)
            .where(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.created_at.desc())
        )
        result = await self.db.execute(query)
        return result.all()

    async def update(self, workspace: Workspace, name: Optional[str], description: Optional[str]) -> Workspace:
        """Update workspace details."""
        if name is not None:
            workspace.name = name.strip()
        if description is not None:
            workspace.description = description.strip() if description else None

        await self.db.commit()
        await self.db.refresh(workspace)
        return workspace

    async def delete(self, workspace: Workspace) -> None:
        """Delete a workspace and cascade delete memberships."""
        await self.db.delete(workspace)
        await self.db.commit()
