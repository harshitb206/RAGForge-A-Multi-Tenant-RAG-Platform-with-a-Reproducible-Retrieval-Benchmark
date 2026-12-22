import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember, WorkspaceRole
from app.core.security import hash_password, create_access_token


async def create_user_and_workspace(
    db: AsyncSession, email: str, name: str, ws_name: str
) -> tuple[User, Workspace, str]:
    """Helper creating a test user, workspace, membership, and returning (user, workspace, auth_token)."""
    user = User(
        email=email,
        name=name,
        password_hash=hash_password("Password123!"),
        is_active=True,
    )
    db.add(user)
    await db.flush()

    ws = Workspace(name=ws_name, owner_id=user.id)
    db.add(ws)
    await db.flush()

    member = WorkspaceMember(
        workspace_id=ws.id,
        user_id=user.id,
        role=WorkspaceRole.OWNER,
    )
    db.add(member)
    await db.commit()
    await db.refresh(user)
    await db.refresh(ws)

    token = create_access_token(subject=str(user.id))
    return user, ws, token


@pytest.mark.asyncio
async def test_idor_workspace_access_and_modification(client: AsyncClient, db_session: AsyncSession):
    """User B cannot GET, PATCH, or DELETE User A's workspace."""
    _, ws_a, token_a = await create_user_and_workspace(db_session, "user_a@test.com", "User A", "Workspace A")
    _, ws_b, token_b = await create_user_and_workspace(db_session, "user_b@test.com", "User B", "Workspace B")

    headers_b = {"Authorization": f"Bearer {token_b}"}

    # READ Attempt
    res_get = await client.get(f"/api/v1/workspaces/{ws_a.id}", headers=headers_b)
    assert res_get.status_code in [403, 404]

    # PATCH Attempt
    res_patch = await client.patch(f"/api/v1/workspaces/{ws_a.id}", json={"name": "Hacked Workspace"}, headers=headers_b)
    assert res_patch.status_code in [403, 404]

    # DELETE Attempt
    res_del = await client.delete(f"/api/v1/workspaces/{ws_a.id}", headers=headers_b)
    assert res_del.status_code in [403, 404]


@pytest.mark.asyncio
async def test_idor_documents_read_write_delete_execute(client: AsyncClient, db_session: AsyncSession):
    """User B cannot read, reprocess, or delete User A's documents."""
    _, ws_a, token_a = await create_user_and_workspace(db_session, "doc_user_a@test.com", "User A", "WS A")
    _, ws_b, token_b = await create_user_and_workspace(db_session, "doc_user_b@test.com", "User B", "WS B")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Upload document as User A
    files = {"file": ("test_doc.txt", b"Sensitive data of User A", "text/plain")}
    res_up = await client.post("/api/v1/documents", data={"workspace_id": str(ws_a.id)}, files=files, headers=headers_a)
    assert res_up.status_code == 201
    doc_id = res_up.json()["id"]

    # User B READ attempt
    res_read = await client.get(f"/api/v1/documents/{doc_id}?workspace_id={ws_a.id}", headers=headers_b)
    assert res_read.status_code in [403, 404]

    # User B EXECUTE (reprocess) attempt
    res_reproc = await client.post(f"/api/v1/documents/{doc_id}/reprocess?workspace_id={ws_a.id}", headers=headers_b)
    assert res_reproc.status_code in [403, 404]

    # User B DELETE attempt
    res_del = await client.delete(f"/api/v1/documents/{doc_id}?workspace_id={ws_a.id}", headers=headers_b)
    assert res_del.status_code in [403, 404]


@pytest.mark.asyncio
async def test_idor_conversations_and_messages(client: AsyncClient, db_session: AsyncSession):
    """User B cannot read, message, update, or delete User A's conversations."""
    _, ws_a, token_a = await create_user_and_workspace(db_session, "conv_user_a@test.com", "User A", "WS A")
    _, ws_b, token_b = await create_user_and_workspace(db_session, "conv_user_b@test.com", "User B", "WS B")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User A creates a conversation
    res_conv = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": str(ws_a.id), "title": "Private Conv A"},
        headers=headers_a,
    )
    assert res_conv.status_code == 201
    conv_id = res_conv.json()["id"]

    # User B READ attempt
    res_read = await client.get(f"/api/v1/conversations/{conv_id}?workspace_id={ws_a.id}", headers=headers_b)
    assert res_read.status_code in [403, 404]

    # User B WRITE message attempt into User A's conversation
    res_msg = await client.post(
        "/api/v1/chat/message",
        json={"workspace_id": str(ws_a.id), "conversation_id": conv_id, "message": "Unauthorized prompt injection"},
        headers=headers_b,
    )
    assert res_msg.status_code in [403, 404]

    # User B PATCH attempt
    res_patch = await client.patch(
        f"/api/v1/conversations/{conv_id}?workspace_id={ws_a.id}",
        json={"title": "Renamed By B"},
        headers=headers_b,
    )
    assert res_patch.status_code in [403, 404]

    # User B DELETE attempt
    res_del = await client.delete(f"/api/v1/conversations/{conv_id}?workspace_id={ws_a.id}", headers=headers_b)
    assert res_del.status_code in [403, 404]


@pytest.mark.asyncio
async def test_idor_collections_and_saved_searches(client: AsyncClient, db_session: AsyncSession):
    """User B cannot read or delete User A's collections or saved searches."""
    _, ws_a, token_a = await create_user_and_workspace(db_session, "col_user_a@test.com", "User A", "WS A")
    _, ws_b, token_b = await create_user_and_workspace(db_session, "col_user_b@test.com", "User B", "WS B")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User A creates collection
    res_col = await client.post(
        f"/api/v1/workspaces/{ws_a.id}/collections",
        json={"name": "Secret Collection A"},
        headers=headers_a,
    )
    assert res_col.status_code == 201
    col_id = res_col.json()["id"]

    # User B LIST collections for Workspace A
    res_list_col = await client.get(f"/api/v1/workspaces/{ws_a.id}/collections", headers=headers_b)
    assert res_list_col.status_code in [403, 404]

    # User B DELETE collection A
    res_del_col = await client.delete(f"/api/v1/workspaces/{ws_a.id}/collections/{col_id}", headers=headers_b)
    assert res_del_col.status_code in [403, 404]

    # User A creates saved search
    res_ss = await client.post(
        f"/api/v1/workspaces/{ws_a.id}/saved-searches",
        json={"name": "Search A", "query": "sensitive query"},
        headers=headers_a,
    )
    assert res_ss.status_code == 201
    ss_id = res_ss.json()["id"]

    # User B LIST saved searches for Workspace A
    res_list_ss = await client.get(f"/api/v1/workspaces/{ws_a.id}/saved-searches", headers=headers_b)
    assert res_list_ss.status_code in [403, 404]

    # User B DELETE saved search A
    res_del_ss = await client.delete(f"/api/v1/workspaces/{ws_a.id}/saved-searches/{ss_id}", headers=headers_b)
    assert res_del_ss.status_code in [403, 404]


@pytest.mark.asyncio
async def test_idor_api_keys_revocation(client: AsyncClient, db_session: AsyncSession):
    """User B cannot list or revoke User A's API Keys."""
    _, ws_a, token_a = await create_user_and_workspace(db_session, "key_user_a@test.com", "User A", "WS A")
    _, ws_b, token_b = await create_user_and_workspace(db_session, "key_user_b@test.com", "User B", "WS B")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User A creates API Key
    res_key = await client.post(
        "/api/v1/api-keys",
        json={"workspace_id": str(ws_a.id), "name": "User A Secret Key"},
        headers=headers_a,
    )
    assert res_key.status_code == 201
    key_id = res_key.json()["id"]

    # User B attempts DELETE (revoke) User A's key
    res_revoke = await client.delete(f"/api/v1/api-keys/{key_id}", headers=headers_b)
    assert res_revoke.status_code in [403, 404]


@pytest.mark.asyncio
async def test_idor_analytics_and_research_evidence(client: AsyncClient, db_session: AsyncSession):
    """User B cannot access Workspace A's analytics overview or research evidence."""
    _, ws_a, _ = await create_user_and_workspace(db_session, "an_user_a@test.com", "User A", "WS A")
    _, ws_b, token_b = await create_user_and_workspace(db_session, "an_user_b@test.com", "User B", "WS B")

    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User B attempts to access Workspace A's analytics overview
    res_an = await client.get(f"/api/v1/analytics/overview?workspace_id={ws_a.id}", headers=headers_b)
    assert res_an.status_code in [403, 404]

    # User B attempts to access Workspace A's research evidence
    res_ev = await client.get(f"/api/v1/research/evidence?workspace_id={ws_a.id}", headers=headers_b)
    assert res_ev.status_code in [403, 404]
