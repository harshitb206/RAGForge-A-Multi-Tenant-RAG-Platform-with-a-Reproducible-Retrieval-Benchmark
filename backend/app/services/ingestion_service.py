import os
import uuid
from pathlib import Path
from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.models.document import Document, DocumentStatus, FileType
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.providers.embeddings.sentence_transformers import LocalEmbeddingProvider
from app.providers.vector.chroma import ChromaVectorStore
from app.rag.retrieval.bm25 import invalidate_bm25_cache
from app.repositories.document_repository import DocumentRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.document import DocumentDetailRead, DocumentRead
from app.services.chunker import TextChunker
from app.services.document_parser import DocumentParser
from app.services.storage import StorageService


class IngestionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.workspace_repo = WorkspaceRepository(db)
        self.storage_svc = StorageService()
        self.parser = DocumentParser()
        self.chunker = TextChunker()
        self.embedder = LocalEmbeddingProvider()
        self.vector_store = ChromaVectorStore()

    async def _verify_workspace_membership(self, workspace_id: UUID, user_id: UUID) -> None:
        member = await self.workspace_repo.get_member(workspace_id, user_id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found or access denied.",
            )

    def _determine_file_type(self, filename: str) -> FileType:
        ext = os.path.splitext(filename)[1].lower()
        if ext == ".pdf":
            return FileType.PDF
        elif ext == ".docx":
            return FileType.DOCX
        elif ext in [".txt", ".text"]:
            return FileType.TXT
        elif ext in [".md", ".markdown"]:
            return FileType.MD
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{ext}'. Allowed formats: .pdf, .docx, .txt, .md",
            )

    async def upload_document(
        self, file: UploadFile, workspace_id: UUID, current_user: User
    ) -> DocumentRead:
        """Saves physical file, creates DB record, and processes document."""
        await self._verify_workspace_membership(workspace_id, current_user.id)

        filename = file.filename or "uploaded_file"
        file_type = self._determine_file_type(filename)
        doc_id = uuid.uuid4()

        # Save physical file to disk
        storage_path, file_size = await self.storage_svc.save_upload_file(
            file, workspace_id, doc_id
        )

        doc = await self.doc_repo.create_document(
            workspace_id=workspace_id,
            uploaded_by=current_user.id,
            filename=self.storage_svc.sanitize_filename(filename),
            original_filename=filename,
            file_type=file_type.value,
            mime_type=file.content_type or "application/octet-stream",
            file_size=file_size,
            storage_path=str(storage_path),
        )

        logger.info(
            "document_upload_started",
            document_id=str(doc.id),
            workspace_id=str(workspace_id),
            user_id=str(current_user.id),
            filename=filename,
        )

        # Process document
        await self.process_document(doc.id, workspace_id)
        refreshed_doc = await self.doc_repo.get_by_id(doc.id, workspace_id)
        return DocumentRead.model_validate(refreshed_doc)

    async def process_document(self, document_id: UUID, workspace_id: UUID) -> None:
        """Parsing, text normalization, chunking, embedding generation, and vector indexing."""
        doc = await self.doc_repo.get_by_id(document_id, workspace_id)
        if not doc:
            return

        await self.doc_repo.update_status(doc, DocumentStatus.PROCESSING)

        try:
            file_path = Path(doc.storage_path)
            if not file_path.exists():
                raise FileNotFoundError(f"Storage path {doc.storage_path} does not exist.")

            # 1. Parse document text
            ext = os.path.splitext(doc.filename)[1]
            parsed_doc = self.parser.parse(file_path, ext)

            if not parsed_doc.raw_text.strip():
                raise ValueError("No extractable text found in document.")

            # 2. Chunk text
            chunks_data = self.chunker.chunk_document(parsed_doc)
            if not chunks_data:
                raise ValueError("Text chunking produced zero valid chunks.")

            # 3. Save chunks to DB
            db_chunks: List[DocumentChunk] = []
            chunk_ids: List[UUID] = []
            chunk_texts: List[str] = []
            chunk_metadatas: List[dict] = []

            for c in chunks_data:
                c_id = uuid.uuid4()
                chunk_ids.append(c_id)
                chunk_texts.append(c.content)
                chunk_metadatas.append(c.metadata)

                db_chunk = DocumentChunk(
                    id=c_id,
                    document_id=document_id,
                    workspace_id=workspace_id,
                    chunk_index=c.chunk_index,
                    content=c.content,
                    character_count=c.character_count,
                    token_count=len(c.content.split()),
                    page_number=c.page_number,
                    metadata_json=c.metadata,
                )
                db_chunks.append(db_chunk)

            await self.doc_repo.create_chunks(db_chunks)

            # 4. Generate embeddings
            embeddings = await self.embedder.embed_documents(chunk_texts)

            # 5. Index into ChromaDB vector store
            await self.vector_store.add_chunks(
                workspace_id=workspace_id,
                document_id=document_id,
                chunk_ids=chunk_ids,
                texts=chunk_texts,
                embeddings=embeddings,
                metadatas=chunk_metadatas,
            )

            # 6. Mark COMPLETED
            await self.doc_repo.update_status(
                doc,
                status=DocumentStatus.COMPLETED,
                page_count=parsed_doc.page_count,
                character_count=parsed_doc.character_count,
                chunk_count=len(db_chunks),
            )

            # Invalidate BM25 cache for workspace so new chunks are indexed on next retrieval
            invalidate_bm25_cache(workspace_id)

            logger.info(
                "document_processing_completed",
                document_id=str(document_id),
                workspace_id=str(workspace_id),
                chunk_count=len(db_chunks),
            )
        except Exception as e:
            logger.error(
                "document_processing_failed",
                document_id=str(document_id),
                workspace_id=str(workspace_id),
                error=str(e),
            )
            await self.doc_repo.update_status(
                doc,
                status=DocumentStatus.FAILED,
                error_message=str(e),
            )

    async def list_documents(
        self,
        workspace_id: UUID,
        current_user: User,
        skip: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[DocumentRead]:
        """Lists documents in workspace after verifying workspace membership with optional pagination."""
        await self._verify_workspace_membership(workspace_id, current_user.id)
        docs = await self.doc_repo.list_by_workspace(workspace_id, skip=skip, limit=limit)
        return [DocumentRead.model_validate(d) for d in docs]

    async def get_document_detail(
        self, document_id: UUID, workspace_id: UUID, current_user: User
    ) -> DocumentDetailRead:
        """Gets document metadata and chunk list after verifying workspace membership."""
        await self._verify_workspace_membership(workspace_id, current_user.id)
        doc = await self.doc_repo.get_by_id(document_id, workspace_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        return DocumentDetailRead.model_validate(doc)

    async def reprocess_document(
        self, document_id: UUID, workspace_id: UUID, current_user: User
    ) -> DocumentRead:
        """Purges old chunks/vectors and reprocesses document."""
        await self._verify_workspace_membership(workspace_id, current_user.id)
        doc = await self.doc_repo.get_by_id(document_id, workspace_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        logger.info("document_reprocess_started", document_id=str(document_id))

        # 1. Purge vector store embeddings
        await self.vector_store.delete_document_chunks(workspace_id, document_id)

        # 2. Purge DB chunks
        await self.doc_repo.delete_chunks_by_document(document_id)

        # 3. Process document again
        await self.process_document(document_id, workspace_id)
        refreshed_doc = await self.doc_repo.get_by_id(document_id, workspace_id)
        return DocumentRead.model_validate(refreshed_doc)

    async def delete_document(
        self, document_id: UUID, workspace_id: UUID, current_user: User
    ) -> None:
        """Purges document vector entries, DB records, and physical file."""
        await self._verify_workspace_membership(workspace_id, current_user.id)
        doc = await self.doc_repo.get_by_id(document_id, workspace_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        # 1. Delete vectors
        await self.vector_store.delete_document_chunks(workspace_id, document_id)

        # 2. Delete DB record & chunks (cascading)
        await self.doc_repo.delete_document(doc)

        # 3. Delete physical storage file
        self.storage_svc.delete_document_file(workspace_id, document_id)

        # 4. Invalidate BM25 cache for workspace
        invalidate_bm25_cache(workspace_id)

        logger.info("document_deleted_completely", document_id=str(document_id))

