import pytest
from httpx import AsyncClient


async def setup_ws(client: AsyncClient, email: str):
    res_auth = await client.post(
        "/api/v1/auth/register",
        json={"name": "Analytics User", "email": email, "password": "Password123!"},
    )
    token = res_auth.json()["access_token"]
    res_ws = await client.post(
        "/api/v1/workspaces",
        json={"name": "Analytics Workspace"},
        headers={"Authorization": f"Bearer {token}"},
    )
    ws_id = res_ws.json()["id"]
    return token, ws_id


@pytest.mark.asyncio
async def test_analytics_endpoints(client: AsyncClient):
    token, ws_id = await setup_ws(client, "analytics_owner@example.com")

    # Overview
    res_ov = await client.get(
        f"/api/v1/workspaces/{ws_id}/analytics/overview",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_ov.status_code == 200
    ov_data = res_ov.json()
    assert "total_queries" in ov_data
    assert "cache_hit_rate" in ov_data

    # Retrieval
    res_ret = await client.get(
        f"/api/v1/workspaces/{ws_id}/analytics/retrieval",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_ret.status_code == 200
    assert "dense_count" in res_ret.json()

    # Latency
    res_lat = await client.get(
        f"/api/v1/workspaces/{ws_id}/analytics/latency",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_lat.status_code == 200
    assert "stages" in res_lat.json()

    # Feedback
    res_fb = await client.get(
        f"/api/v1/workspaces/{ws_id}/analytics/feedback",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_fb.status_code == 200
    assert "feedback_rate" in res_fb.json()
