import time
from typing import Any, Dict, List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.logging import logger
from app.providers.embeddings.sentence_transformers import LocalEmbeddingProvider
from app.providers.vector.chroma import ChromaVectorStore
from app.rag.retrieval.types import RetrievedChunk
from app.repositories.document_repository import DocumentRepository


class DenseRetriever:
    """Baseline dense retriever using SentenceTransformers query embeddings and ChromaDB vector search."""

    def __init__(
        self,
        embedding_provider: Optional[LocalEmbeddingProvider] = None,
        vector_store: Optional[ChromaVectorStore] = None,
    ):
        self.embedding_provider = embedding_provider or LocalEmbeddingProvider()
        self.vector_store = vector_store or ChromaVectorStore()

    async def retrieve(
        self,
        workspace_id: UUID,
        query: str,
        top_k: int = 5,
        db_session: Optional[AsyncSession] = None,
    ) -> List[RetrievedChunk]:
        """Embeds query and retrieves top_k nearest neighbor document chunks from workspace collection."""
        if not query.strip():
            return []

        # 1. Generate query embedding
        t_emb0 = time.perf_counter()
        query_embedding = await self.embedding_provider.embed_query(query)
        self.last_embedding_latency_ms = (time.perf_counter() - t_emb0) * 1000.0

        # 2. Query workspace collection in ChromaDB
        t_vec0 = time.perf_counter()
        raw_results = await self.vector_store.query_chunks(
            workspace_id=workspace_id,
            query_embedding=query_embedding,
            top_k=top_k,
        )
        self.last_dense_latency_ms = (time.perf_counter() - t_vec0) * 1000.0

        if not raw_results:
            return []

        # 3. Lookup document names from Database if session available
        doc_repo = DocumentRepository(db_session) if db_session else None
        doc_names_cache: Dict[str, str] = {}

        formatted_chunks: List[RetrievedChunk] = []
        for idx, res in enumerate(raw_results, start=1):
            meta = res.get("metadata", {})
            doc_id_str = meta.get("document_id", "")
            doc_name = meta.get("original_filename", "Document")

            if doc_repo and doc_id_str and doc_id_str not in doc_names_cache:
                try:
                    doc = await doc_repo.get_by_id(UUID(doc_id_str), workspace_id)
                    if doc:
                        doc_names_cache[doc_id_str] = doc.original_filename
                except Exception as e:
                    logger.warning("retrieval_doc_lookup_failed", doc_id=doc_id_str, error=str(e))

            resolved_doc_name = doc_names_cache.get(doc_id_str, doc_name)

            chunk_obj = RetrievedChunk(
                chunk_id=res["chunk_id"],
                document_id=doc_id_str,
                document_name=resolved_doc_name,
                content=res["content"],
                page_number=meta.get("page_number", 1),
                chunk_index=meta.get("chunk_index", 0),
                score=res["score"],
                retrieval_strategy="dense",
                dense_rank=idx,
            )
            formatted_chunks.append(chunk_obj)

        return formatted_chunks
