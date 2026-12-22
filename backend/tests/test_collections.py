import pytest
from httpx import AsyncClient


async def setup_workspace(client: AsyncClient, email: str):
    res_auth = await client.post(
        "/api/v1/auth/register",
        json={"name": "Col User", "email": email, "password": "Password123!"},
    )
    token = res_auth.json()["access_token"]
    res_ws = await client.post(
        "/api/v1/workspaces",
        json={"name": "Collection Workspace"},
        headers={"Authorization": f"Bearer {token}"},
    )
    ws_id = res_ws.json()["id"]
    return token, ws_id


@pytest.mark.asyncio
async def test_collections_crud_and_isolation(client: AsyncClient):
    token_a, ws_a = await setup_workspace(client, "col_a@example.com")
    token_b, ws_b = await setup_workspace(client, "col_b@example.com")

    # 1. Create Collection in Workspace A
    res_create = await client.post(
        f"/api/v1/workspaces/{ws_a}/collections",
        json={"name": "Legal Briefs", "description": "Legal docs collection"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_create.status_code == 201
    col = res_create.json()
    assert col["name"] == "Legal Briefs"
    col_id = col["id"]

    # 2. List Collections in Workspace A
    res_list_a = await client.get(
        f"/api/v1/workspaces/{ws_a}/collections",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_list_a.status_code == 200
    assert len(res_list_a.json()) == 1

    # 3. Workspace B cannot access Workspace A collection
    res_get_b = await client.get(
        f"/api/v1/workspaces/{ws_b}/collections/{col_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert res_get_b.status_code in (403, 404)

    # 4. Update Collection
    res_upd = await client.put(
        f"/api/v1/workspaces/{ws_a}/collections/{col_id}",
        json={"name": "Updated Legal Briefs"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_upd.status_code == 200
    assert res_upd.json()["name"] == "Updated Legal Briefs"

    # 5. Delete Collection
    res_del = await client.delete(
        f"/api/v1/workspaces/{ws_a}/collections/{col_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_del.status_code == 204
