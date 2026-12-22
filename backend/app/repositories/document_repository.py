from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.document import Document, DocumentStatus
from app.models.document_chunk import DocumentChunk


class DocumentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_document(
        self,
        workspace_id: UUID,
        uploaded_by: UUID,
        filename: str,
        original_filename: str,
        file_type: str,
        mime_type: str,
        file_size: int,
        storage_path: str,
    ) -> Document:
        """Creates a new Document DB record in status UPLOADED."""
        doc = Document(
            workspace_id=workspace_id,
            uploaded_by=uploaded_by,
            filename=filename,
            original_filename=original_filename,
            file_type=file_type,
            mime_type=mime_type,
            file_size=file_size,
            storage_path=storage_path,
            status=DocumentStatus.UPLOADED.value,
        )
        self.db.add(doc)
        await self.db.commit()
        await self.db.refresh(doc)
        return doc

    async def get_by_id(self, document_id: UUID, workspace_id: Optional[UUID] = None) -> Optional[Document]:
        """Fetch document by ID with optional workspace scoping."""
        query = select(Document).options(selectinload(Document.chunks)).where(Document.id == document_id)
        if workspace_id:
            query = query.where(Document.workspace_id == workspace_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_by_workspace(
        self,
        workspace_id: UUID,
        skip: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[Document]:
        """List documents for a specific workspace ordered by created_at desc with optional pagination."""
        query = (
            select(Document)
            .where(Document.workspace_id == workspace_id)
            .order_by(Document.created_at.desc())
        )
        if skip is not None:
            query = query.offset(skip)
        if limit is not None:
            query = query.limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_status(
        self,
        document: Document,
        status: DocumentStatus,
        error_message: Optional[str] = None,
        page_count: Optional[int] = None,
        character_count: Optional[int] = None,
        chunk_count: Optional[int] = None,
    ) -> Document:
        """Updates document status, metrics, and processed timestamp."""
        document.status = status.value
        document.error_message = error_message

        if page_count is not None:
            document.page_count = page_count
        if character_count is not None:
            document.character_count = character_count
        if chunk_count is not None:
            document.chunk_count = chunk_count

        if status == DocumentStatus.COMPLETED:
            document.processed_at = datetime.now(timezone.utc)

        await self.db.commit()
        await self.db.refresh(document)
        return document

    async def create_chunks(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """Bulk inserts DocumentChunk records."""
        if not chunks:
            return []
        self.db.add_all(chunks)
        await self.db.commit()
        return chunks

    async def delete_chunks_by_document(self, document_id: UUID) -> None:
        """Purges all DocumentChunk records for a document."""
        await self.db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
        await self.db.commit()

    async def delete_document(self, document: Document) -> None:
        """Deletes document record (cascading deletes chunks)."""
        await self.db.delete(document)
        await self.db.commit()
