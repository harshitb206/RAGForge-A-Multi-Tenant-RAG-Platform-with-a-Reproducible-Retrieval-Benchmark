from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from uuid import UUID


class EmbeddingProvider(ABC):
    """Abstract interface for document and query text embedding generation."""

    @abstractmethod
    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Batch embedding generation for text chunks."""
        pass

    @abstractmethod
    async def embed_query(self, text: str) -> List[float]:
        """Single embedding generation for query text."""
        pass

    @abstractmethod
    def get_dimension(self) -> int:
        """Returns vector embedding dimension (e.g. 384 for all-MiniLM-L6-v2)."""
        pass


class VectorStore(ABC):
    """Abstract interface for vector database storage and search operations."""

    @abstractmethod
    async def add_chunks(
        self,
        workspace_id: UUID,
        document_id: UUID,
        chunk_ids: List[UUID],
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        """Stores chunk vectors and metadata into vector database."""
        pass

    @abstractmethod
    async def delete_document_chunks(self, workspace_id: UUID, document_id: UUID) -> None:
        """Purges all vector embeddings associated with a document."""
        pass

    @abstractmethod
    async def delete_workspace_chunks(self, workspace_id: UUID) -> None:
        """Purges all vector embeddings associated with an entire workspace."""
        pass
