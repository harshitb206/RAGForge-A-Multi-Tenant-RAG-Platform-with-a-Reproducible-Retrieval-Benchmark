import pytest
from httpx import AsyncClient


async def setup_ws(client: AsyncClient, email: str):
    res_auth = await client.post(
        "/api/v1/auth/register",
        json={"name": "Saved User", "email": email, "password": "Password123!"},
    )
    token = res_auth.json()["access_token"]
    res_ws = await client.post(
        "/api/v1/workspaces",
        json={"name": "Saved Searches Workspace"},
        headers={"Authorization": f"Bearer {token}"},
    )
    ws_id = res_ws.json()["id"]
    return token, ws_id


@pytest.mark.asyncio
async def test_saved_searches_lifecycle(client: AsyncClient):
    token, ws_id = await setup_ws(client, "saved_owner@example.com")

    # 1. Create Saved Search
    res_create = await client.post(
        f"/api/v1/workspaces/{ws_id}/saved-searches",
        json={
            "name": "BM25 Parameters Search",
            "query": "BM25Okapi parameters",
            "retrieval_strategy": "bm25",
            "reranking_enabled": True,
            "compression_enabled": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_create.status_code == 201
    search_data = res_create.json()
    assert search_data["name"] == "BM25 Parameters Search"
    search_id = search_data["id"]

    # 2. List Saved Searches
    res_list = await client.get(
        f"/api/v1/workspaces/{ws_id}/saved-searches",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_list.status_code == 200
    items = res_list.json()
    assert len(items) == 1
    assert items[0]["query"] == "BM25Okapi parameters"

    # 3. Delete Saved Search
    res_del = await client.delete(
        f"/api/v1/workspaces/{ws_id}/saved-searches/{search_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_del.status_code == 204
