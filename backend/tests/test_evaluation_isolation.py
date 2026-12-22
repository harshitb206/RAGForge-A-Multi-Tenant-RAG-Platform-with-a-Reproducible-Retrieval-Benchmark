import uuid
import pytest
from app.evaluation.dataset_service import DatasetService
from app.evaluation.types import DatasetCreateSchema, QuestionCreateSchema, GroundTruthSchema
from app.models.user import User
from app.models.workspace import Workspace


@pytest.mark.asyncio
async def test_workspace_isolation_datasets(db_session):
    user = User(email=f"user_{uuid.uuid4()}@example.com", password_hash="pw", name="Test User")
    db_session.add(user)
    await db_session.flush()

    ws1 = Workspace(name="WS1", description="Workspace 1", owner_id=user.id)
    db_session.add(ws1)
    await db_session.flush()

    ws1_id = ws1.id
    ws2_id = uuid.uuid4()

    svc = DatasetService(db_session)

    q1 = QuestionCreateSchema(query_text="Q1", ground_truth=GroundTruthSchema(ground_truth_chunk_ids=["c1"]))
    ds1 = await svc.create_dataset(ws1_id, DatasetCreateSchema(name="Workspace 1 DS", questions=[q1]))

    # List datasets for Workspace 1
    ds_ws1 = await svc.list_datasets(ws1_id)
    assert len(ds_ws1) == 1
    assert ds_ws1[0].id == ds1.id

    # List datasets for Workspace 2 (must be empty!)
    ds_ws2 = await svc.list_datasets(ws2_id)
    assert len(ds_ws2) == 0

    # Cross-workspace retrieval attempt (must return None)
    ds_cross = await svc.get_dataset(ws2_id, ds1.id)
    assert ds_cross is None
