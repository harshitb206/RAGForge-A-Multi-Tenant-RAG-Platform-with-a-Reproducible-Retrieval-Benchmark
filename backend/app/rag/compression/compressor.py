import time
from typing import Any, List, Optional
from uuid import UUID
from app.core.config import settings
from app.rag.compression.base import BaseContextCompressor
from app.rag.compression.extractor import SentenceExtractor
from app.rag.compression.types import CompressedChunk, CompressionResult


class LocalContextCompressor(BaseContextCompressor):
    """
    Local, deterministic context compressor.
    Filters retrieved/reranked chunks to query-relevant sentences,
    calculates compression metrics, and preserves full citation metadata.
    """

    def __init__(
        self,
        extractor: Optional[SentenceExtractor] = None,
        min_relevance: float = None,
        max_sentences_per_chunk: int = None,
        max_chars: int = None,
    ):
        self.extractor = extractor or SentenceExtractor()
        self.min_relevance = (
            min_relevance if min_relevance is not None else settings.CONTEXT_COMPRESSION_MIN_RELEVANCE
        )
        self.max_sentences_per_chunk = (
            max_sentences_per_chunk if max_sentences_per_chunk is not None else settings.CONTEXT_COMPRESSION_TOP_SENTENCES
        )
        self.max_chars = (
            max_chars if max_chars is not None else settings.CONTEXT_COMPRESSION_MAX_CHARS
        )

    def compress(self, query: str, chunks: List[Any]) -> CompressionResult:
        start_time = time.perf_counter()

        if not chunks:
            return CompressionResult(
                compressed_context="",
                compressed_chunks=[],
                original_context_chars=0,
                compressed_context_chars=0,
                compression_ratio=1.0,
                original_chunk_count=0,
                retained_chunk_count=0,
                compression_latency_ms=0.0
            )

        original_context_blocks = []
        compressed_chunk_objs: List[CompressedChunk] = []
        compressed_context_blocks = []

        total_original_chars = 0
        total_compressed_chars = 0

        for idx, chunk in enumerate(chunks):
            # Support both dict and object chunk representations
            if isinstance(chunk, dict):
                doc_id = chunk.get("document_id")
                doc_name = chunk.get("document_name", "Document")
                chunk_id_val = chunk.get("chunk_id")
                chunk_idx_val = chunk.get("chunk_index", idx)
                page_num_val = chunk.get("page_number", 1)
                score_val = chunk.get("score", 0.0)
                strat_val = chunk.get("retrieval_strategy", "dense")
                rerank_score_val = chunk.get("rerank_score")
                rerank_rank_val = chunk.get("rerank_rank")
                text_val = chunk.get("text") or chunk.get("content") or ""
            else:
                doc_id = chunk.document_id
                doc_name = chunk.document_name
                chunk_id_val = chunk.chunk_id
                chunk_idx_val = chunk.chunk_index
                page_num_val = chunk.page_number or 1
                score_val = chunk.score
                strat_val = getattr(chunk, "retrieval_strategy", "dense")
                rerank_score_val = getattr(chunk, "rerank_score", None)
                rerank_rank_val = getattr(chunk, "rerank_rank", None)
                text_val = getattr(chunk, "text", None) or getattr(chunk, "content", "")

            total_original_chars += len(text_val)

            # Extract query-relevant sentences
            sentences = self.extractor.extract_relevant_sentences(
                text=text_val,
                query=query,
                min_relevance=self.min_relevance,
                max_sentences=self.max_sentences_per_chunk,
            )

            compressed_text = " ".join(sentences) if sentences else text_val
            total_compressed_chars += len(compressed_text)

            # Convert doc_id to UUID safely
            doc_uuid = doc_id if isinstance(doc_id, UUID) else UUID(str(doc_id))

            comp_chunk = CompressedChunk(
                document_id=doc_uuid,
                document_name=doc_name,
                chunk_id=str(chunk_id_val) if chunk_id_val else None,
                chunk_index=chunk_idx_val,
                page_number=page_num_val,
                score=score_val,
                retrieval_strategy=strat_val,
                rerank_score=rerank_score_val,
                rerank_rank=rerank_rank_val,
                extracted_sentences=sentences,
                content=compressed_text,
            )
            compressed_chunk_objs.append(comp_chunk)

            block_header = f"[Source: {doc_name} | Page {page_num_val} | Chunk #{chunk_idx_val + 1}]"
            compressed_context_blocks.append(f"{block_header}\n{compressed_text}")

        # Join compressed context blocks
        full_compressed_context = "\n\n".join(compressed_context_blocks)

        # Enforce max_chars limit if configured
        if len(full_compressed_context) > self.max_chars:
            full_compressed_context = full_compressed_context[:self.max_chars]
            total_compressed_chars = len(full_compressed_context)

        # Calculate ratio safely
        ratio = (
            round(total_compressed_chars / max(1, total_original_chars), 3)
            if total_original_chars > 0
            else 1.0
        )

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        return CompressionResult(
            compressed_context=full_compressed_context,
            compressed_chunks=compressed_chunk_objs,
            original_context_chars=total_original_chars,
            compressed_context_chars=total_compressed_chars,
            compression_ratio=ratio,
            original_chunk_count=len(chunks),
            retained_chunk_count=len(compressed_chunk_objs),
            compression_latency_ms=elapsed_ms,
        )
