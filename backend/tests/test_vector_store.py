import pytest
import uuid
import tempfile
import shutil
from app.providers.vector.chroma import ChromaVectorStore
from app.providers.embeddings.sentence_transformers import LocalEmbeddingProvider


@pytest.fixture
def temp_chroma_dir():
    tmpdir = tempfile.mkdtemp()
    yield tmpdir
    shutil.rmtree(tmpdir, ignore_errors=True)


@pytest.mark.asyncio
async def test_chroma_vector_store_add_and_delete(temp_chroma_dir):
    embedding_provider = LocalEmbeddingProvider()
    vector_store = ChromaVectorStore(persist_dir=temp_chroma_dir)

    workspace_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    chunk_1_id = uuid.uuid4()
    chunk_2_id = uuid.uuid4()

    texts = [
        "RAGForge provides scalable hybrid document retrieval.",
        "PostgreSQL and ChromaDB are used for structured metadata and vector search.",
    ]
    chunk_ids = [chunk_1_id, chunk_2_id]
    embeddings = await embedding_provider.embed_documents(texts)
    metadatas = [
        {"chunk_index": 0, "page_number": 1, "file_type": "TXT"},
        {"chunk_index": 1, "page_number": 1, "file_type": "TXT"},
    ]

    # Test adding chunks asynchronously
    await vector_store.add_chunks(
        workspace_id=workspace_id,
        document_id=doc_id,
        chunk_ids=chunk_ids,
        texts=texts,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    client = vector_store._get_client()
    col_name = vector_store._format_collection_name(workspace_id)
    col = client.get_collection(col_name)
    assert col.count() == 2

    # Test vector deletion
    await vector_store.delete_document_chunks(
        workspace_id=workspace_id,
        document_id=doc_id,
    )
    assert col.count() == 0
