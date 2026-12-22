import uuid
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember, WorkspaceRole
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository


@pytest.mark.asyncio
async def test_unique_email_constraint(db_session: AsyncSession):
    user_repo = UserRepository(db_session)
    await user_repo.create("User 1", "unique@example.com", hash_password("pass1"))

    # Attempt second user with same email
    with pytest.raises(IntegrityError):
        await user_repo.create("User 2", "unique@example.com", hash_password("pass2"))


@pytest.mark.asyncio
async def test_unique_workspace_membership_constraint(db_session: AsyncSession):
    user_repo = UserRepository(db_session)
    ws_repo = WorkspaceRepository(db_session)

    user = await user_repo.create("Member User", "member@example.com", hash_password("pass"))
    ws = await ws_repo.create("Constraint WS", "Description", user.id)

    # Attempt to add user as member a second time to same workspace
    duplicate_member = WorkspaceMember(
        workspace_id=ws.id,
        user_id=user.id,
        role=WorkspaceRole.MEMBER.value,
    )
    db_session.add(duplicate_member)

    with pytest.raises(IntegrityError):
        await db_session.commit()


@pytest.mark.asyncio
async def test_user_deletion_cascades(db_session: AsyncSession):
    user_repo = UserRepository(db_session)
    ws_repo = WorkspaceRepository(db_session)

    user = await user_repo.create("Cascade User", "cascade@example.com", hash_password("pass"))
    ws = await ws_repo.create("Cascade WS", "Description", user.id)
    ws_id = ws.id

    # Delete user
    await db_session.delete(user)
    await db_session.commit()

    # Verify workspace is also deleted via cascade
    deleted_ws = await ws_repo.get_by_id(ws_id)
    assert deleted_ws is None
