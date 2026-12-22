import pytest
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.workspace import Workspace
from app.rag.service import RAGService
from app.schemas.rag import RAGQueryRequest
from app.schemas.workspace import WorkspaceCreate
from app.services.ingestion_service import IngestionService
from app.services.workspace_service import WorkspaceService

TEST_DOC_TEXT = """
# Advanced RAG System Architecture

## 1. Query Rewriting and Reformulation
Query rewriting replaces ambiguous user input with precise technical search queries. Parameter tuning includes LLM temperature and system instruction formatting.

## 2. Parent-Child Context Reconstruction
Parent sections store larger contextual blocks while child chunks maintain fine-grained search index entries. Parent-child reconstruction map child hits to parent section context.

## 3. Hypothetical Document Embeddings (HyDE)
HyDE generates hypothetical passage responses for query dense vector search. HyDE generated text is strictly isolated to retrieval and is never cited as source evidence.
"""


@pytest.mark.asyncio
async def test_advanced_rag_end_to_end(db_session: AsyncSession):
    # 1. Setup User & Workspace
    ws_svc = WorkspaceService(db_session)
    user = User(
        name="Advanced RAG Tester",
        email=f"adv_eval_{uuid4().hex[:6]}@example.com",
        password_hash="HashedPassword123!",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    ws = await ws_svc.create_workspace(
        req=WorkspaceCreate(name=f"Adv Workspace {uuid4().hex[:6]}"),
        current_user=user,
    )

    # 2. Ingest Document
    ingest_svc = IngestionService(db_session)
    doc = await ingest_svc.doc_repo.create_document(
        workspace_id=ws.id,
        uploaded_by=user.id,
        filename="adv_doc.md",
        original_filename="adv_doc.md",
        file_type="MD",
        mime_type="text/markdown",
        file_size=len(TEST_DOC_TEXT),
        storage_path="/tmp/adv_doc.md",
    )

    with open("/tmp/adv_doc.md", "w") as f:
        f.write(TEST_DOC_TEXT)

    await ingest_svc.process_document(doc.id, ws.id)

    # 3. Test RAGQuery with Advanced RAG enabled
    rag_svc = RAGService(db_session=db_session)
    req = RAGQueryRequest(
        workspace_id=ws.id,
        query="How does HyDE work?",
        top_k=3,
        retrieval_strategy="dense",
        reranking_enabled=True,
        compression_enabled=True,
        verification_enabled=True,
        advanced_rag={
          "enabled": True,
          "query_rewriting": True,
          "query_expansion": True,
          "multi_query": True,
          "hyde": True,
          "parent_child": True,
        },
    )

    res = await rag_svc.execute_query(req, user)

    assert res.answer is not None
    assert isinstance(res.answer, str)
    assert res.retrieval.advanced_enabled is True
    assert res.retrieval.advanced is not None
    assert res.retrieval.advanced.query_rewriting_enabled is True
    assert res.retrieval.advanced.query_expansion_enabled is True
    assert res.retrieval.advanced.multi_query_enabled is True
    assert res.retrieval.advanced.hyde_enabled is True
    assert res.retrieval.advanced.parent_child_enabled is True
    # Citation metadata check
    assert len(res.sources) > 0
    for src in res.sources:
        assert src.document_name == "adv_doc.md"
