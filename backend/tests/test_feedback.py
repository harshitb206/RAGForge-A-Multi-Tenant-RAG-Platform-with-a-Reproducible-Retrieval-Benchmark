import pytest
from httpx import AsyncClient


async def setup_ws(client: AsyncClient, email: str):
    res_auth = await client.post(
        "/api/v1/auth/register",
        json={"name": "FB User", "email": email, "password": "Password123!"},
    )
    token = res_auth.json()["access_token"]
    res_ws = await client.post(
        "/api/v1/workspaces",
        json={"name": "Feedback Workspace"},
        headers={"Authorization": f"Bearer {token}"},
    )
    ws_id = res_ws.json()["id"]
    return token, ws_id


@pytest.mark.asyncio
async def test_submit_and_list_feedback(client: AsyncClient):
    token, ws_id = await setup_ws(client, "feedback_user@example.com")

    # 1. Submit Positive Feedback
    res_fb = await client.post(
        f"/api/v1/workspaces/{ws_id}/feedback",
        json={
            "rating": "positive",
            "feedback_text": "Great precise citations",
            "reason": "accurate_citations",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_fb.status_code == 201
    fb = res_fb.json()
    assert fb["rating"] == "positive"

    # 2. List Feedback
    res_list = await client.get(
        f"/api/v1/workspaces/{ws_id}/feedback",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_list.status_code == 200
    items = res_list.json()
    assert len(items) == 1
    assert items[0]["reason"] == "accurate_citations"
