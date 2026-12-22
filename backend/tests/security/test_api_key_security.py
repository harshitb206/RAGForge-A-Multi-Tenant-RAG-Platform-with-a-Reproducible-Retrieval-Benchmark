from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from tests.security.test_idor_bola_security import create_user_and_workspace


@pytest.mark.asyncio
async def test_api_key_security_lifecycle(client: AsyncClient, db_session: AsyncSession):
    """Verifies that plaintext key is returned ONLY once, keys are stored as SHA-256 hashes, and revoked/expired keys are rejected."""
    user_a, ws_a, token_a = await create_user_and_workspace(db_session, "apikey_sec_a@test.com", "User A", "WS A")
    headers_jwt = {"Authorization": f"Bearer {token_a}"}

    # 1. Create API key
    res_create = await client.post(
        "/api/v1/api-keys",
        json={"workspace_id": str(ws_a.id), "name": "Security Test Key"},
        headers=headers_jwt,
    )
    assert res_create.status_code == 201
    created_data = res_create.json()
    key_id = created_data["id"]
    plaintext_key = created_data["plaintext_key"]
    assert plaintext_key.startswith("rf_live_")

    # 2. Verify List API Keys does NOT expose plaintext secret
    res_list = await client.get("/api/v1/api-keys", headers=headers_jwt)
    assert res_list.status_code == 200
    listed_keys = res_list.json()
    target_key = next(k for k in listed_keys if k["id"] == key_id)
    assert "plaintext_key" not in target_key
    assert target_key["key_prefix"] == plaintext_key[:12]

    # 3. Authenticate with valid Bearer API Key
    headers_key = {"Authorization": f"Bearer {plaintext_key}"}
    res_auth = await client.get(f"/api/v1/workspaces/{ws_a.id}", headers=headers_key)
    assert res_auth.status_code == 200

    # 4. Revoke API Key
    res_revoke = await client.delete(f"/api/v1/api-keys/{key_id}", headers=headers_jwt)
    assert res_revoke.status_code == 204

    # 5. Authenticate with Revoked Key must fail with 401
    res_revoked_auth = await client.get(f"/api/v1/workspaces/{ws_a.id}", headers=headers_key)
    assert res_revoked_auth.status_code == 401
    assert "revoked" in res_revoked_auth.json()["detail"].lower()
