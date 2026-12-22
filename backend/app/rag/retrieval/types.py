import enum
from typing import Any, Dict, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class RetrievalStrategy(str, enum.Enum):
    DENSE = "dense"
    BM25 = "bm25"
    HYBRID = "hybrid"


class RetrievedChunk(BaseModel):
    """Shared retrieval result structure for dense, BM25, and hybrid fusion."""
    model_config = ConfigDict(from_attributes=True)

    chunk_id: str
    document_id: str
    document_name: str
    content: str
    page_number: Optional[int] = 1
    chunk_index: int = 0
    score: float = 0.0
    retrieval_strategy: str = "dense"

    # Hybrid RRF Research Metadata
    dense_rank: Optional[int] = None
    bm25_rank: Optional[int] = None
    rrf_score: Optional[float] = None

    # Phase 8 Reranking Research Metadata
    rerank_score: Optional[float] = None
    rerank_rank: Optional[int] = None

    # Phase 12 Advanced Metadata
    metadata_json: Optional[Dict[str, Any]] = None

    @property
    def text(self) -> str:
        """Alias returning chunk content text for cross-encoder pairing."""
        return self.content

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "document_name": self.document_name,
            "content": self.content,
            "text": self.text,
            "page_number": self.page_number,
            "chunk_index": self.chunk_index,
            "score": self.score,
            "retrieval_strategy": self.retrieval_strategy,
            "dense_rank": self.dense_rank,
            "bm25_rank": self.bm25_rank,
            "rrf_score": self.rrf_score,
            "rerank_score": self.rerank_score,
            "rerank_rank": self.rerank_rank,
        }
