import copy
from typing import Dict, List, Optional, Set, Tuple
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.logging import logger
from app.models.document_chunk import DocumentChunk
from app.rag.advanced.types import ParentChildMetadata
from app.rag.retrieval.types import RetrievedChunk


class ParentChildRetriever:
    """Parent-Child Context Reconstruction for RAG retrieval."""

    async def reconstruct_parent_context(
        self,
        retrieved_chunks: List[RetrievedChunk],
        workspace_id: UUID,
        db_session: AsyncSession,
    ) -> Tuple[List[RetrievedChunk], ParentChildMetadata]:
        """Maps retrieved child chunks to their full parent section content without context duplication."""
        if not retrieved_chunks:
            return [], ParentChildMetadata(enabled=True)

        reconstructed_chunks: List[RetrievedChunk] = []
        seen_parent_ids: Set[str] = set()
        seen_content_hashes: Set[int] = set()
        parent_count = 0
        total_chars = 0

        # Collect child chunk IDs and parent chunk IDs
        parent_ids_to_fetch: List[UUID] = []
        for c in retrieved_chunks:
            # Check metadata or model attributes
            p_id = None
            if hasattr(c, "metadata") and isinstance(c.metadata, dict):
                p_id = c.metadata.get("parent_chunk_id")
            if not p_id and hasattr(c, "parent_chunk_id"):
                p_id = getattr(c, "parent_chunk_id")

            if p_id:
                try:
                    parent_ids_to_fetch.append(UUID(str(p_id)))
                except Exception:
                    pass

        # Query database for parent chunks if any
        parent_map: Dict[str, DocumentChunk] = {}
        if parent_ids_to_fetch:
            stmt = select(DocumentChunk).where(
                DocumentChunk.workspace_id == workspace_id,
                DocumentChunk.id.in_(parent_ids_to_fetch),
            )
            res = await db_session.execute(stmt)
            for p_chunk in res.scalars().all():
                parent_map[str(p_chunk.id)] = p_chunk

        for chunk in retrieved_chunks:
            c_copy = chunk.model_copy() if hasattr(chunk, "model_copy") else copy.deepcopy(chunk)
            chunk_meta = getattr(chunk, "metadata", None) or getattr(chunk, "metadata_json", None) or {}

            p_id_str = chunk_meta.get("parent_chunk_id") if isinstance(chunk_meta, dict) else None
            embedded_parent_text = chunk_meta.get("parent_content") if isinstance(chunk_meta, dict) else None

            # Check if parent chunk exists in DB map or embedded parent content in metadata
            parent_obj = parent_map.get(str(p_id_str)) if p_id_str else None

            parent_text = None
            parent_key = None

            if parent_obj:
                parent_text = parent_obj.content
                parent_key = str(parent_obj.id)
            elif embedded_parent_text:
                parent_text = embedded_parent_text
                parent_key = str(hash(embedded_parent_text))

            if parent_text and parent_key:
                if parent_key not in seen_parent_ids:
                    seen_parent_ids.add(parent_key)
                    # Expand child chunk content to parent content while preserving citation metadata
                    c_copy.content = parent_text
                    parent_count += 1
                    total_chars += len(parent_text)
                    reconstructed_chunks.append(c_copy)
                else:
                    # Parent context already included for a previous sibling chunk; skip duplicate parent block
                    logger.debug("skipping_duplicate_parent_context", parent_key=parent_key)
            else:
                # No parent found or parent retrieval disabled; keep child chunk intact
                c_hash = hash(c_copy.content)
                if c_hash not in seen_content_hashes:
                    seen_content_hashes.add(c_hash)
                    total_chars += len(c_copy.content)
                    reconstructed_chunks.append(c_copy)

        meta = ParentChildMetadata(
            enabled=True,
            parent_chunks_reconstructed=parent_count,
            child_chunks_mapped=len(retrieved_chunks),
            total_parent_context_chars=total_chars,
        )

        logger.info(
            "parent_child_reconstruction_completed",
            child_count=len(retrieved_chunks),
            parent_reconstructed_count=parent_count,
            final_chunk_count=len(reconstructed_chunks),
        )

        return reconstructed_chunks, meta
