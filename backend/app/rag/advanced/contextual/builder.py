from typing import Dict, List, Optional
from app.rag.advanced.types import ContextualRetrievalMetadata


class ContextualChunkBuilder:
    """Builds contextualized chunk representations for enhanced retrieval and indexing."""

    @staticmethod
    def build_contextual_content(
        content: str,
        document_name: str,
        section_heading: Optional[str] = None,
        page_number: Optional[int] = None,
    ) -> str:
        """Constructs a contextualized string prepending document & section headers for search indexing."""
        clean_content = content.strip()
        header_parts = [f"Document: {document_name}"]

        if section_heading:
            header_parts.append(f"Section: {section_heading}")
        if page_number:
            header_parts.append(f"Page: {page_number}")

        header_str = " | ".join(header_parts)
        return f"[{header_str}]\n{clean_content}"

    @staticmethod
    def extract_search_text(chunk_content: str, metadata_json: Optional[Dict] = None) -> str:
        """Returns contextualized text for vector search / BM25 indexing if present, falling back to original content."""
        if metadata_json and isinstance(metadata_json, dict):
            ctx_text = metadata_json.get("contextual_content")
            if ctx_text and str(ctx_text).strip():
                return str(ctx_text).strip()
        return chunk_content
