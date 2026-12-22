from typing import Any, Dict, List, Union
from app.core.config import settings
from app.core.logging import logger
from app.rag.retrieval.types import RetrievedChunk


class ContextBuilder:
    """Formats retrieved chunks into clean structured prompt context blocks while enforcing length limits."""

    def __init__(self, max_chars: int = settings.RAG_MAX_CONTEXT_CHARS):
        self.max_chars = max_chars

    def build_context(self, chunks: List[Union[RetrievedChunk, Dict[str, Any]]]) -> str:
        """Constructs formatted context text block from retrieved chunks."""
        if not chunks:
            return "No relevant information was found in the indexed workspace documents."

        context_blocks = []
        accumulated_length = 0

        for idx, chunk in enumerate(chunks, 1):
            if isinstance(chunk, dict):
                doc_name = chunk.get("document_name", "Document")
                page_num = chunk.get("page_number", 1)
                chunk_idx = chunk.get("chunk_index", 0)
                content = chunk.get("content", "").strip()
            else:
                doc_name = chunk.document_name
                page_num = chunk.page_number or 1
                chunk_idx = chunk.chunk_index or 0
                content = chunk.content.strip()

            block_header = f"[Source {idx}]\nDocument: {doc_name}\nPage: {page_num}\nChunk: {chunk_idx}\n"
            block_body = f"<untrusted_document_context>\n{content}\n</untrusted_document_context>\n"
            full_block = f"{block_header}{block_body}\n"

            if accumulated_length + len(full_block) > self.max_chars:
                logger.info(
                    "context_truncated",
                    max_chars=self.max_chars,
                    included_chunks=idx - 1,
                    total_chunks=len(chunks),
                )
                break

            context_blocks.append(full_block)
            accumulated_length += len(full_block)

        if not context_blocks:
            return "No relevant information was found within context length limits."

        return "".join(context_blocks).strip()
