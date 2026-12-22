from typing import List
from app.rag.reranking.base import BaseReranker
from app.rag.retrieval.types import RetrievedChunk


class NoOpReranker(BaseReranker):
    """Bypass reranker that preserves original chunk order and metadata, truncating to top_k."""

    def rerank(
        self,
        query: str,
        chunks: List[RetrievedChunk],
        top_k: int = 5,
    ) -> List[RetrievedChunk]:
        if not chunks or top_k <= 0:
            return []
        return chunks[:top_k]
