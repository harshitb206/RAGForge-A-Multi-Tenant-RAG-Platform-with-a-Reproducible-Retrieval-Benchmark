from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.document import DocumentDetailRead, DocumentRead
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/documents", tags=["Documents & Knowledge Base"])


@router.post("", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    workspace_id: UUID = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Uploads a document (PDF, DOCX, TXT, MD) to the specified workspace and triggers ingestion."""
    service = IngestionService(db)
    return await service.upload_document(file, workspace_id, current_user)


@router.get("", response_model=List[DocumentRead])
async def list_documents(
    workspace_id: UUID = Query(...),
    skip: Optional[int] = Query(None, ge=0, description="Offset for pagination"),
    limit: Optional[int] = Query(None, ge=1, le=500, description="Limit for pagination"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists documents belonging to a workspace with optional pagination (workspace membership required)."""
    service = IngestionService(db)
    return await service.list_documents(workspace_id, current_user, skip=skip, limit=limit)


@router.get("/{document_id}", response_model=DocumentDetailRead)
async def get_document(
    document_id: UUID,
    workspace_id: UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets metadata and chunk details for a single document."""
    service = IngestionService(db)
    return await service.get_document_detail(document_id, workspace_id, current_user)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    workspace_id: UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Deletes document physical file, DB records, chunks, and ChromaDB vector embeddings."""
    service = IngestionService(db)
    await service.delete_document(document_id, workspace_id, current_user)
    return None


@router.post("/{document_id}/reprocess", response_model=DocumentRead)
async def reprocess_document(
    document_id: UUID,
    workspace_id: UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Clears old vector embeddings/chunks and reprocesses document text."""
    service = IngestionService(db)
    return await service.reprocess_document(document_id, workspace_id, current_user)
