from abc import ABC, abstractmethod
from typing import List
from app.rag.retrieval.types import RetrievedChunk


class BaseReranker(ABC):
    """Abstract base class for second-stage candidate chunk rerankers."""

    @abstractmethod
    def rerank(
        self,
        query: str,
        chunks: List[RetrievedChunk],
        top_k: int = 5,
    ) -> List[RetrievedChunk]:
        """Reranks retrieved candidate chunks by relevance to the query."""
        pass
