import pytest
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Iso User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Isolation Test Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_phase10_workspace_isolation(client: AsyncClient):
    # Workspace A: Secret Document A
    token_a, headers_a, ws_a_id = await create_user_and_workspace(client, "iso10_a@example.com", "Workspace Alpha")
    await client.post(
        "/api/v1/documents",
        data={"workspace_id": str(ws_a_id)},
        files={"file": ("secret_a.md", b"Confidential Project Alpha: Code name Phoenix.", "text/markdown")},
        headers=headers_a,
    )

    # Workspace B: Secret Document B
    token_b, headers_b, ws_b_id = await create_user_and_workspace(client, "iso10_b@example.com", "Workspace Beta")
    await client.post(
        "/api/v1/documents",
        data={"workspace_id": str(ws_b_id)},
        files={"file": ("secret_b.md", b"Confidential Project Beta: Code name Pegasus.", "text/markdown")},
        headers=headers_b,
    )

    # Query Workspace A asking about Phoenix with compression & verification
    res_a = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_a_id,
            "query": "What is the code name for Project Alpha?",
            "compression_enabled": True,
            "verification_enabled": True,
        },
        headers=headers_a,
    )
    assert res_a.status_code == 200
    data_a = res_a.json()
    assert "Phoenix" in data_a["answer"]
    assert "Pegasus" not in data_a["answer"]

    # Verify no source chunks from Workspace B appear in Workspace A results
    doc_names_a = [s["document_name"] for s in data_a["sources"]]
    assert "secret_b.md" not in doc_names_a

    # Query Workspace B asking about Phoenix - should NOT find Phoenix
    res_b = await client.post(
        "/api/v1/rag/query",
        json={
            "workspace_id": ws_b_id,
            "query": "What is the code name for Project Alpha?",
            "compression_enabled": True,
            "verification_enabled": True,
        },
        headers=headers_b,
    )
    assert res_b.status_code == 200
    data_b = res_b.json()
    assert "Phoenix" not in data_b["answer"]
    doc_names_b = [s["document_name"] for s in data_b["sources"]]
    assert "secret_a.md" not in doc_names_b
