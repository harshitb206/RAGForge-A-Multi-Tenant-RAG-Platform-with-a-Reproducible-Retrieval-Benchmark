import pytest
from uuid import uuid4
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Chat User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Chat Test Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_create_and_list_conversations(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "conv_user@example.com", "Conv Workspace"
    )

    # 1. Create conversation
    res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id, "title": "Architecture Q&A"},
        headers=headers,
    )
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Architecture Q&A"
    assert data["workspace_id"] == ws_id
    conv_id = data["id"]

    # 2. List conversations
    list_res = await client.get(
        f"/api/v1/conversations?workspace_id={ws_id}",
        headers=headers,
    )
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] == 1
    assert list_data["conversations"][0]["id"] == conv_id

    # 3. Get single conversation details
    get_res = await client.get(
        f"/api/v1/conversations/{conv_id}?workspace_id={ws_id}",
        headers=headers,
    )
    assert get_res.status_code == 200
    assert get_res.json()["id"] == conv_id


@pytest.mark.asyncio
async def test_update_and_delete_conversation(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(
        client, "edit_conv@example.com", "Edit Conv WS"
    )

    # Create conversation
    create_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_id},
        headers=headers,
    )
    conv_id = create_res.json()["id"]

    # Rename title
    update_res = await client.patch(
        f"/api/v1/conversations/{conv_id}?workspace_id={ws_id}",
        json={"title": "Updated Title"},
        headers=headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["title"] == "Updated Title"

    # Delete conversation
    del_res = await client.delete(
        f"/api/v1/conversations/{conv_id}?workspace_id={ws_id}",
        headers=headers,
    )
    assert del_res.status_code == 204

    # Verify 404 after deletion
    get_res = await client.get(
        f"/api/v1/conversations/{conv_id}?workspace_id={ws_id}",
        headers=headers,
    )
    assert get_res.status_code == 404


@pytest.mark.asyncio
async def test_conversation_workspace_isolation(client: AsyncClient):
    token_a, headers_a, ws_a_id = await create_user_and_workspace(
        client, "usera_conv@example.com", "Workspace A"
    )
    token_b, headers_b, ws_b_id = await create_user_and_workspace(
        client, "userb_conv@example.com", "Workspace B"
    )

    # User A creates conversation in Workspace A
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"workspace_id": ws_a_id, "title": "Private Conv A"},
        headers=headers_a,
    )
    conv_a_id = conv_res.json()["id"]

    # User B attempts to view User A's conversation -> HTTP 404
    res_b = await client.get(
        f"/api/v1/conversations/{conv_a_id}?workspace_id={ws_a_id}",
        headers=headers_b,
    )
    assert res_b.status_code == 404

    # User B attempts to delete User A's conversation -> HTTP 404
    del_b = await client.delete(
        f"/api/v1/conversations/{conv_a_id}?workspace_id={ws_a_id}",
        headers=headers_b,
    )
    assert del_b.status_code == 404
