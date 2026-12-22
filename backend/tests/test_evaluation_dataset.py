import uuid
import pytest
from app.evaluation.dataset_service import DatasetService
from app.evaluation.types import DatasetCreateSchema, QuestionCreateSchema, GroundTruthSchema
from app.models.user import User
from app.models.workspace import Workspace


@pytest.mark.asyncio
async def test_dataset_crud_and_versioning(db_session):
    user = User(email=f"user_{uuid.uuid4()}@example.com", password_hash="pw", name="Test User")
    db_session.add(user)
    await db_session.flush()

    ws = Workspace(name="Test Workspace DS", description="Test", owner_id=user.id)
    db_session.add(ws)
    await db_session.flush()

    svc = DatasetService(db_session)

    # 1. Create dataset
    q1 = QuestionCreateSchema(
        query_text="What is BM25Okapi?",
        expected_query_type="KEYWORD",
        ground_truth=GroundTruthSchema(
            ground_truth_chunk_ids=["chunk_1"],
            expected_answer="BM25Okapi is a lexical search algorithm.",
        ),
    )
    create_data = DatasetCreateSchema(
        name="Test Evaluation Dataset",
        description="Dataset for testing",
        questions=[q1],
    )
    ds = await svc.create_dataset(ws.id, create_data)
    assert ds.id is not None
    assert ds.version == 1
    assert len(ds.questions) == 1

    # 2. Add question (bumps version to 2)
    q2 = QuestionCreateSchema(
        query_text="What is cross encoder reranking?",
        expected_query_type="SEMANTIC",
        ground_truth=GroundTruthSchema(ground_truth_chunk_ids=["chunk_2"]),
    )
    await svc.add_question(ds.id, q2)
    await db_session.commit()

    ds_updated = await svc.get_dataset(ws.id, ds.id)
    assert ds_updated.version == 2
    assert len(ds_updated.questions) == 2


@pytest.mark.asyncio
async def test_dataset_json_csv_import_export(db_session):
    user = User(email=f"user_{uuid.uuid4()}@example.com", password_hash="pw", name="Test User")
    db_session.add(user)
    await db_session.flush()

    ws = Workspace(name="Test Workspace Export", description="Test", owner_id=user.id)
    db_session.add(ws)
    await db_session.flush()

    svc = DatasetService(db_session)
    q1 = QuestionCreateSchema(
        query_text="Sample Query",
        ground_truth=GroundTruthSchema(ground_truth_chunk_ids=["c10"]),
    )
    ds = await svc.create_dataset(
        ws.id, DatasetCreateSchema(name="Export DS", questions=[q1])
    )

    # Export JSON
    json_data = await svc.export_json(ws.id, ds.id)
    assert json_data["name"] == "Export DS"
    assert len(json_data["questions"]) == 1

    # Export CSV
    csv_str = await svc.export_csv(ws.id, ds.id)
    assert "Sample Query" in csv_str
    assert "c10" in csv_str

    # Import JSON
    imported_ds = await svc.import_json(ws.id, json_data)
    assert imported_ds.name == "Export DS"
    assert len(imported_ds.questions) == 1
