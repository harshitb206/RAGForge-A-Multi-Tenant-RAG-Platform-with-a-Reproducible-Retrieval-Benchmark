from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.saved_search import SavedSearchCreate, SavedSearchRead, SavedSearchUpdate
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse
from app.rag.service import RAGService
from app.rag.advanced.types import AdvancedRAGConfig
from app.services.saved_search_service import SavedSearchService
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces/{workspace_id}/saved-searches", tags=["Saved Searches"])


@router.post("", response_model=SavedSearchRead, status_code=status.HTTP_201_CREATED)
async def create_saved_search(
    workspace_id: UUID,
    req: SavedSearchCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Saves a search query and its RAG pipeline configuration."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = SavedSearchService(db)
    return await service.create_saved_search(req, workspace_id, current_user)


@router.get("", response_model=List[SavedSearchRead])
async def list_saved_searches(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists saved searches in a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = SavedSearchService(db)
    return await service.list_saved_searches(workspace_id, current_user)


@router.get("/{saved_search_id}", response_model=SavedSearchRead)
async def get_saved_search(
    workspace_id: UUID,
    saved_search_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets details of a saved search."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = SavedSearchService(db)
    saved_search = await service.get_saved_search(saved_search_id, workspace_id)
    return SavedSearchRead.model_validate(saved_search)


@router.patch("/{saved_search_id}", response_model=SavedSearchRead)
async def update_saved_search(
    workspace_id: UUID,
    saved_search_id: UUID,
    req: SavedSearchUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Updates a saved search configuration."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = SavedSearchService(db)
    return await service.update_saved_search(saved_search_id, req, workspace_id)


@router.delete("/{saved_search_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_search(
    workspace_id: UUID,
    saved_search_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Deletes a saved search."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = SavedSearchService(db)
    await service.delete_saved_search(saved_search_id, workspace_id)


@router.post("/{saved_search_id}/execute", response_model=RAGQueryResponse)
async def execute_saved_search(
    workspace_id: UUID,
    saved_search_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Executes a saved search query using the full existing RAG pipeline."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    saved_svc = SavedSearchService(db)
    saved_search = await saved_svc.get_saved_search(saved_search_id, workspace_id)

    adv_config = None
    if saved_search.advanced_rag_config:
        adv_config = AdvancedRAGConfig(**saved_search.advanced_rag_config)

    query_req = RAGQueryRequest(
        workspace_id=workspace_id,
        query=saved_search.query,
        retrieval_strategy=saved_search.retrieval_strategy,
        reranking_enabled=saved_search.reranking_enabled,
        compression_enabled=saved_search.compression_enabled,
        verification_enabled=saved_search.verification_enabled,
        collection_id=saved_search.collection_id,
        advanced_rag=adv_config,
    )

    rag_service = RAGService(db)
    return await rag_service.execute_query(query_req, current_user)
