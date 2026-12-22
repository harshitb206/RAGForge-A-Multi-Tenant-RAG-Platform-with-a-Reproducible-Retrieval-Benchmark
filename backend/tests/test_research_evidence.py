import pytest
from httpx import AsyncClient


async def setup_ws(client: AsyncClient, email: str):
    res_auth = await client.post(
        "/api/v1/auth/register",
        json={"name": "Research User", "email": email, "password": "Password123!"},
    )
    token = res_auth.json()["access_token"]
    res_ws = await client.post(
        "/api/v1/workspaces",
        json={"name": "Research Workspace"},
        headers={"Authorization": f"Bearer {token}"},
    )
    ws_id = res_ws.json()["id"]
    return token, ws_id


@pytest.mark.asyncio
async def test_research_evidence_and_export(client: AsyncClient):
    token, ws_id = await setup_ws(client, "research_owner@example.com")

    # 1. Log Evidence Record
    res_create = await client.post(
        f"/api/v1/workspaces/{ws_id}/research/evidence",
        json={
            "title": "Context Compression Ratio Study",
            "research_question": "Does compression reduce context by >40% without accuracy loss?",
            "configuration": {"compression_enabled": True},
            "metrics": {"compression_ratio": 0.55, "mrr_at_5": 0.88},
            "observation": "Context reduced by 45% with 0% drop in MRR@5.",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_create.status_code == 201
    ev_data = res_create.json()
    ev_id = ev_data["id"]

    # 2. List Evidence
    res_list = await client.get(
        f"/api/v1/workspaces/{ws_id}/research/evidence",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_list.status_code == 200
    assert len(res_list.json()) == 1

    # 3. Export as JSON
    res_json = await client.get(
        f"/api/v1/workspaces/{ws_id}/research/evidence/{ev_id}/export?format=json",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_json.status_code == 200
    assert "Context Compression Ratio Study" in res_json.text

    # 4. Export as CSV
    res_csv = await client.get(
        f"/api/v1/workspaces/{ws_id}/research/evidence/{ev_id}/export?format=csv",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_csv.status_code == 200
    assert "Field,Value" in res_csv.text
