from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.collection import (
    CollectionCreate,
    CollectionDocumentAssign,
    CollectionRead,
    CollectionUpdate,
)
from app.services.collection_service import CollectionService
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces/{workspace_id}/collections", tags=["Collections"])


@router.post("", response_model=CollectionRead, status_code=status.HTTP_201_CREATED)
async def create_collection(
    workspace_id: UUID,
    req: CollectionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Creates a new document collection within a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = CollectionService(db)
    return await service.create_collection(req, workspace_id)


@router.get("", response_model=List[CollectionRead])
async def list_collections(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists all document collections in a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = CollectionService(db)
    return await service.list_collections(workspace_id)


@router.get("/{collection_id}", response_model=CollectionRead)
async def get_collection(
    workspace_id: UUID,
    collection_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets details for a specific collection."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = CollectionService(db)
    return await service.get_collection(collection_id, workspace_id)


@router.put("/{collection_id}", response_model=CollectionRead)
async def update_collection(
    workspace_id: UUID,
    collection_id: UUID,
    req: CollectionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Updates collection metadata."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = CollectionService(db)
    return await service.update_collection(collection_id, req, workspace_id)


@router.delete("/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection(
    workspace_id: UUID,
    collection_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Deletes a collection (documents are retained but unassigned)."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = CollectionService(db)
    await service.delete_collection(collection_id, workspace_id)


@router.post("/{collection_id}/documents", status_code=status.HTTP_204_NO_CONTENT)
async def assign_documents_to_collection(
    workspace_id: UUID,
    collection_id: UUID,
    req: CollectionDocumentAssign,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Assigns documents to a collection."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = CollectionService(db)
    await service.assign_documents(collection_id, req.document_ids, workspace_id)
