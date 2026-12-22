from uuid import UUID
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.evaluation import EvaluationDataset


async def setup_ws_and_dataset(client: AsyncClient, db: AsyncSession, email: str):
    res_auth = await client.post(
        "/api/v1/auth/register",
        json={"name": "Exp User", "email": email, "password": "Password123!"},
    )
    token = res_auth.json()["access_token"]
    res_ws = await client.post(
        "/api/v1/workspaces",
        json={"name": "Experiment Workspace"},
        headers={"Authorization": f"Bearer {token}"},
    )
    ws_id = res_ws.json()["id"]

    # Create dummy dataset directly
    dataset = EvaluationDataset(
        workspace_id=UUID(ws_id),
        name="Experiment Test Dataset",
        description="Dataset for testing experiments",
    )
    db.add(dataset)
    await db.commit()
    await db.refresh(dataset)
    return token, ws_id, str(dataset.id)


@pytest.mark.asyncio
async def test_experiments_creation_and_listing(client: AsyncClient, db_session: AsyncSession):
    token, ws_id, dataset_id = await setup_ws_and_dataset(client, db_session, "exp_owner@example.com")

    # Create Experiment
    res_create = await client.post(
        f"/api/v1/workspaces/{ws_id}/experiments",
        json={
            "name": "Reranking Impact Study",
            "hypothesis": "Reranking improves top-1 precision",
            "dataset_id": dataset_id,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_create.status_code == 201
    exp = res_create.json()
    assert exp["name"] == "Reranking Impact Study"
    exp_id = exp["id"]

    # List Experiments
    res_list = await client.get(
        f"/api/v1/workspaces/{ws_id}/experiments",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_list.status_code == 200
    items = res_list.json()
    assert len(items) == 1
    assert items[0]["id"] == exp_id
