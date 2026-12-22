import pytest
from httpx import AsyncClient


async def create_test_user(client: AsyncClient, email: str, name: str = "Test User") -> str:
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123!"},
    )
    return res.json()["access_token"]


@pytest.mark.asyncio
async def test_create_workspace_success(client: AsyncClient):
    token = await create_test_user(client, "ws_owner@example.com", "WS Owner")

    ws_payload = {
        "name": "Finance Q3 RAG Workspace",
        "description": "Workspace for analyzing quarterly reports.",
    }
    response = await client.post(
        "/api/v1/workspaces",
        json=ws_payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Finance Q3 RAG Workspace"
    assert data["description"] == "Workspace for analyzing quarterly reports."
    assert data["role"] == "OWNER"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_workspaces_isolation(client: AsyncClient):
    token_a = await create_test_user(client, "usera@example.com", "User A")
    token_b = await create_test_user(client, "userb@example.com", "User B")

    # User A creates Workspace A
    res_a = await client.post(
        "/api/v1/workspaces",
        json={"name": "Workspace A"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    ws_a_id = res_a.json()["id"]

    # User B creates Workspace B
    res_b = await client.post(
        "/api/v1/workspaces",
        json={"name": "Workspace B"},
        headers={"Authorization": f"Bearer {token_b}"},
    )

    # User A lists workspaces -> sees only Workspace A
    list_a = await client.get(
        "/api/v1/workspaces",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert list_a.status_code == 200
    workspaces_a = list_a.json()
    assert len(workspaces_a) == 1
    assert workspaces_a[0]["id"] == ws_a_id

    # User B lists workspaces -> sees only Workspace B
    list_b = await client.get(
        "/api/v1/workspaces",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert list_b.status_code == 200
    workspaces_b = list_b.json()
    assert len(workspaces_b) == 1
    assert workspaces_b[0]["name"] == "Workspace B"


@pytest.mark.asyncio
async def test_get_workspace_authorization(client: AsyncClient):
    token_a = await create_test_user(client, "user1@example.com", "User 1")
    token_b = await create_test_user(client, "user2@example.com", "User 2")

    res_a = await client.post(
        "/api/v1/workspaces",
        json={"name": "Private Project A"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    ws_id = res_a.json()["id"]

    # User A can get workspace
    get_a = await client.get(
        f"/api/v1/workspaces/{ws_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert get_a.status_code == 200

    # User B cannot access User A's workspace
    get_b = await client.get(
        f"/api/v1/workspaces/{ws_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert get_b.status_code == 404


@pytest.mark.asyncio
async def test_update_workspace_owner_only(client: AsyncClient):
    token_owner = await create_test_user(client, "owner@example.com", "Owner")
    token_stranger = await create_test_user(client, "stranger@example.com", "Stranger")

    res = await client.post(
        "/api/v1/workspaces",
        json={"name": "Original Name", "description": "Original Description"},
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    ws_id = res.json()["id"]

    # Stranger attempt update -> 404
    stranger_update = await client.patch(
        f"/api/v1/workspaces/{ws_id}",
        json={"name": "Hacked Name"},
        headers={"Authorization": f"Bearer {token_stranger}"},
    )
    assert stranger_update.status_code == 404

    # Owner update -> 200 Success
    owner_update = await client.patch(
        f"/api/v1/workspaces/{ws_id}",
        json={"name": "Updated Name", "description": "Updated Description"},
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    assert owner_update.status_code == 200
    assert owner_update.json()["name"] == "Updated Name"
    assert owner_update.json()["description"] == "Updated Description"


@pytest.mark.asyncio
async def test_delete_workspace_owner_only(client: AsyncClient):
    token_owner = await create_test_user(client, "del_owner@example.com", "Owner")
    token_stranger = await create_test_user(client, "del_stranger@example.com", "Stranger")

    res = await client.post(
        "/api/v1/workspaces",
        json={"name": "Workspace To Delete"},
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    ws_id = res.json()["id"]

    # Stranger delete attempt -> 404
    del_stranger = await client.delete(
        f"/api/v1/workspaces/{ws_id}",
        headers={"Authorization": f"Bearer {token_stranger}"},
    )
    assert del_stranger.status_code == 404

    # Owner delete attempt -> 204
    del_owner = await client.delete(
        f"/api/v1/workspaces/{ws_id}",
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    assert del_owner.status_code == 204

    # Verify workspace no longer exists
    get_res = await client.get(
        f"/api/v1/workspaces/{ws_id}",
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    assert get_res.status_code == 404
