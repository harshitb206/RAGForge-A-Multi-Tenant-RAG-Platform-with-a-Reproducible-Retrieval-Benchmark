from abc import ABC, abstractmethod
from typing import Any, List
from app.rag.compression.types import CompressionResult


class BaseContextCompressor(ABC):
    """Abstract Base Class for RAG Context Compressors."""

    @abstractmethod
    def compress(self, query: str, chunks: List[Any]) -> CompressionResult:
        """
        Compresses retrieved/reranked chunks relative to user query.
        Returns CompressionResult containing compressed context string,
        retained chunks with intact citation metadata, and compression metrics.
        """
        pass
