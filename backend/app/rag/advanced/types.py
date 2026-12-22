from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AdvancedRAGConfig(BaseModel):
    """Configuration overrides per query for Phase 12 Advanced RAG techniques."""
    enabled: Optional[bool] = Field(default=None, description="Global enable/disable toggle for Advanced RAG.")
    query_rewriting: Optional[bool] = Field(default=None, description="Enable query rewriting via LLM.")
    query_expansion: Optional[bool] = Field(default=None, description="Enable query expansion.")
    query_expansion_count: Optional[int] = Field(default=None, ge=1, le=10, description="Number of query expansion variations.")
    multi_query: Optional[bool] = Field(default=None, description="Enable multi-query retrieval with RRF fusion.")
    multi_query_count: Optional[int] = Field(default=None, ge=1, le=10, description="Number of multi-queries to generate.")
    hyde: Optional[bool] = Field(default=None, description="Enable HyDE (Hypothetical Document Embeddings).")
    parent_child: Optional[bool] = Field(default=None, description="Enable parent-child chunk context reconstruction.")
    contextual_retrieval: Optional[bool] = Field(default=None, description="Enable contextual chunk retrieval.")


@dataclass
class QueryRewriteResult:
    original_query: str
    rewritten_query: str
    rewritten: bool = False
    transformation_latency_ms: float = 0.0
    provider: Optional[str] = None


@dataclass
class QueryExpansionResult:
    original_query: str
    expanded_queries: List[str] = field(default_factory=list)
    expansion_count: int = 0
    expansion_latency_ms: float = 0.0


@dataclass
class MultiQueryResult:
    original_query: str
    generated_queries: List[str] = field(default_factory=list)
    query_count: int = 0
    retrieval_latency_ms: float = 0.0


@dataclass
class HyDEResult:
    query: str
    hypothetical_document: str
    document_length: int = 0
    generation_latency_ms: float = 0.0
    embedding_latency_ms: float = 0.0
    provider: Optional[str] = None
    used_for_retrieval: bool = True


@dataclass
class ParentChildMetadata:
    enabled: bool = False
    parent_chunks_reconstructed: int = 0
    child_chunks_mapped: int = 0
    total_parent_context_chars: int = 0


@dataclass
class ContextualRetrievalMetadata:
    enabled: bool = False
    contextual_chunks_retrieved: int = 0


class AdvancedRAGMetadata(BaseModel):
    """Response metadata exposing Phase 12 Advanced RAG execution statistics."""
    enabled: bool = False
    query_rewriting_enabled: bool = False
    original_query: Optional[str] = None
    rewritten_query: Optional[str] = None
    query_rewriting_latency_ms: float = 0.0

    query_expansion_enabled: bool = False
    expanded_queries: List[str] = Field(default_factory=list)
    query_expansion_latency_ms: float = 0.0

    multi_query_enabled: bool = False
    multi_queries: List[str] = Field(default_factory=list)
    multi_query_count: int = 0
    multi_query_latency_ms: float = 0.0

    hyde_enabled: bool = False
    hyde_document: Optional[str] = None
    hyde_document_length: int = 0
    hyde_latency_ms: float = 0.0

    parent_child_enabled: bool = False
    parent_chunks_reconstructed: int = 0
    total_parent_context_chars: int = 0

    contextual_retrieval_enabled: bool = False
    contextual_chunks_retrieved: int = 0

    transformation_latency_ms: float = 0.0
