from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class CompressedChunk(BaseModel):
    document_id: UUID
    document_name: str
    chunk_id: Optional[str] = None
    chunk_index: int
    page_number: int
    score: float
    retrieval_strategy: Optional[str] = "dense"
    rerank_score: Optional[float] = None
    rerank_rank: Optional[int] = None
    extracted_sentences: List[str] = Field(default_factory=list)
    content: str


class CompressionResult(BaseModel):
    compressed_context: str
    compressed_chunks: List[CompressedChunk] = Field(default_factory=list)
    original_context_chars: int = 0
    compressed_context_chars: int = 0
    compression_ratio: float = 1.0
    original_chunk_count: int = 0
    retained_chunk_count: int = 0
    compression_latency_ms: float = 0.0

    @property
    def metadata(self) -> "CompressionMetadata":
        return CompressionMetadata(
            enabled=True,
            original_context_chars=self.original_context_chars,
            compressed_context_chars=self.compressed_context_chars,
            compression_ratio=self.compression_ratio,
            original_chunk_count=self.original_chunk_count,
            retained_chunk_count=self.retained_chunk_count,
            latency_ms=self.compression_latency_ms,
        )


class CompressionMetadata(BaseModel):
    enabled: bool = False
    original_context_chars: int = 0
    compressed_context_chars: int = 0
    compression_ratio: float = 1.0
    original_chunk_count: int = 0
    retained_chunk_count: int = 0
    latency_ms: float = 0.0
