import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, name: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": f"{ws_name} desc"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_adaptive_workspace_isolation(client: AsyncClient):
    _, headers_a, ws_id_a = await create_user_and_workspace(
        client, "user_a_adaptive@example.com", "User A", "Workspace A"
    )
    _, headers_b, ws_id_b = await create_user_and_workspace(
        client, "user_b_adaptive@example.com", "User B", "Workspace B"
    )

    # User B tries to query Workspace A with adaptive routing -> HTTP 403 / 404
    unauthorized_res = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_id_a,
            "query": "BM25Okapi parameters",
            "adaptive_enabled": True,
        },
        headers=headers_b,
    )
    assert unauthorized_res.status_code in (403, 404)
