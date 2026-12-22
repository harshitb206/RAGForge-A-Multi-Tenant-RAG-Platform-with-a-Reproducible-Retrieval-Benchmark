import time
from typing import Dict, List, Optional
from uuid import UUID
from rank_bm25 import BM25Okapi
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.logging import logger
from app.core.config import settings
from app.rag.retrieval.text_analysis import analyze
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.rag.retrieval.types import RetrievedChunk


class BM25WorkspaceIndex:
    def __init__(self, bm25: BM25Okapi, chunks: List[DocumentChunk], doc_names: List[str]):
        self.bm25 = bm25
        self.chunks = chunks
        self.doc_names = doc_names
        self.created_at = time.time()


# Global in-memory cache for workspace BM25 indexes
_BM25_INDEX_CACHE: Dict[str, BM25WorkspaceIndex] = {}


def invalidate_bm25_cache(workspace_id: Optional[UUID] = None) -> None:
    """Invalidates BM25 index cache for a specific workspace or all workspaces."""
    global _BM25_INDEX_CACHE
    if workspace_id is not None:
        key = str(workspace_id)
        stale = [k for k in _BM25_INDEX_CACHE if k == key or k.startswith(key + ":")]
        for k in stale:
            del _BM25_INDEX_CACHE[k]
        if stale:
            logger.info("bm25_cache_invalidated", workspace_id=key)
    else:
        _BM25_INDEX_CACHE.clear()
        logger.info("bm25_cache_cleared_all")


class BM25Retriever:
    """Workspace-scoped BM25 lexical retriever powered by rank_bm25 BM25Okapi with index caching."""

    def __init__(self, analyzer: Optional[str] = None):
        self.analyzer = analyzer or settings.BM25_ANALYZER

    def cache_key(self, workspace_id: UUID) -> str:
        """Index cache key. The default analyzer keeps the bare workspace id (backwards compatible)."""
        ws = str(workspace_id)
        return ws if self.analyzer == "basic" else f"{ws}:{self.analyzer}"

    def _tokenize(self, text: str) -> List[str]:
        """Deterministic tokenization; see app.rag.retrieval.text_analysis for the analyzers."""
        return analyze(text, self.analyzer)

    async def retrieve(
        self,
        workspace_id: UUID,
        query: str,
        top_k: int = 5,
        db_session: Optional[AsyncSession] = None,
    ) -> List[RetrievedChunk]:
        """Queries workspace document chunks using cached BM25Okapi lexical matching."""
        if not query.strip():
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        ws_key = self.cache_key(workspace_id)
        cached = _BM25_INDEX_CACHE.get(ws_key)

        if cached is not None:
            bm25 = cached.bm25
            chunks = cached.chunks
            doc_names = cached.doc_names
        else:
            if not db_session:
                return []

            # 1. Query all chunks for active workspace
            stmt = (
                select(DocumentChunk, Document.original_filename)
                .join(Document, DocumentChunk.document_id == Document.id)
                .where(DocumentChunk.workspace_id == workspace_id)
                .order_by(DocumentChunk.created_at.asc())
            )
            res = await db_session.execute(stmt)
            rows = res.all()

            if not rows:
                logger.info("bm25_retrieval_no_chunks", workspace_id=ws_key)
                return []

            chunks = [row[0] for row in rows]
            doc_names = [row[1] for row in rows]

            # 2. Tokenize corpus & build BM25 index
            corpus_tokens = [self._tokenize(c.content) for c in chunks]

            if not any(corpus_tokens):
                return []

            bm25 = BM25Okapi(corpus_tokens)
            _BM25_INDEX_CACHE[ws_key] = BM25WorkspaceIndex(bm25, chunks, doc_names)
            logger.info("bm25_index_built_and_cached", workspace_id=ws_key, analyzer=self.analyzer, chunk_count=len(chunks))

        # 3. Compute BM25 scores using cached index
        scores = bm25.get_scores(query_tokens)

        # 4. Rank chunks by score descending
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        results: List[RetrievedChunk] = []
        for idx in ranked_indices[:top_k]:
            score = float(scores[idx])
            # Only include if score > 0 (or fallback if empty)
            if score <= 0.0 and len(results) >= 1:
                continue

            chunk = chunks[idx]
            doc_name = doc_names[idx]

            results.append(
                RetrievedChunk(
                    chunk_id=str(chunk.id),
                    document_id=str(chunk.document_id),
                    document_name=doc_name,
                    content=chunk.content,
                    page_number=chunk.page_number or 1,
                    chunk_index=chunk.chunk_index or 0,
                    score=round(score, 4),
                    retrieval_strategy="bm25",
                    bm25_rank=len(results) + 1,
                )
            )

        logger.info(
            "bm25_retrieval_completed",
            workspace_id=ws_key,
            returned_count=len(results),
            top_k=top_k,
        )

        return results

