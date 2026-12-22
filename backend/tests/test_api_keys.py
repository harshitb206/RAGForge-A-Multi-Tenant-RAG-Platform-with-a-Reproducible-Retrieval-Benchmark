import pytest
from httpx import AsyncClient


async def create_test_user_and_workspace(client: AsyncClient, email: str):
    res_auth = await client.post(
        "/api/v1/auth/register",
        json={"name": "API Key User", "email": email, "password": "Password123!"},
    )
    token = res_auth.json()["access_token"]
    res_ws = await client.post(
        "/api/v1/workspaces",
        json={"name": "API Key Workspace"},
        headers={"Authorization": f"Bearer {token}"},
    )
    ws_id = res_ws.json()["id"]
    return token, ws_id


@pytest.mark.asyncio
async def test_api_key_lifecycle_and_authentication(client: AsyncClient):
    token, ws_id = await create_test_user_and_workspace(client, "apikey_owner@example.com")

    # 1. Create API Key
    res_create = await client.post(
        "/api/v1/api-keys",
        json={"name": "Production Key"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_create.status_code == 201
    data = res_create.json()
    assert "plaintext_key" in data
    raw_key = data["plaintext_key"]
    assert raw_key.startswith("rf_live_")
    key_id = data["id"]
    assert data["key_prefix"] == raw_key[:12]

    # 2. Authenticate endpoint using the plaintext API Key
    res_ws_auth = await client.get(
        "/api/v1/workspaces",
        headers={"Authorization": f"Bearer {raw_key}"},
    )
    assert res_ws_auth.status_code == 200
    workspaces = res_ws_auth.json()
    assert len(workspaces) == 1
    assert workspaces[0]["id"] == ws_id

    # 3. List API Keys (plaintext key must NOT be included in list)
    res_list = await client.get(
        "/api/v1/api-keys",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_list.status_code == 200
    keys_list = res_list.json()
    assert len(keys_list) == 1
    assert "plaintext_key" not in keys_list[0]
    assert keys_list[0]["id"] == key_id

    # 4. Revoke API Key
    res_revoke = await client.delete(
        f"/api/v1/api-keys/{key_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_revoke.status_code == 204

    # 5. Revoked API key must fail authentication
    res_revoked_auth = await client.get(
        "/api/v1/workspaces",
        headers={"Authorization": f"Bearer {raw_key}"},
    )
    assert res_revoked_auth.status_code == 401
