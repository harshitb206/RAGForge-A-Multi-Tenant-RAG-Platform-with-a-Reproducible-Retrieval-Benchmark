from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.research import (
    ReproducibilitySnapshotRead,
    ResearchEvidenceCreate,
    ResearchEvidenceRead,
)
from app.services.research_service import ResearchService
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces/{workspace_id}/research", tags=["Research Operations"])


@router.post("/evidence", response_model=ResearchEvidenceRead, status_code=status.HTTP_201_CREATED)
async def create_evidence(
    workspace_id: UUID,
    req: ResearchEvidenceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Logs a new research evidence record with hypothesis, metrics, observations, and limitations."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ResearchService(db)
    return await service.create_evidence(req, workspace_id)


@router.get("/evidence", response_model=List[ResearchEvidenceRead])
async def list_evidence(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists research evidence log entries for a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ResearchService(db)
    return await service.list_evidence(workspace_id)


@router.get("/evidence/{evidence_id}", response_model=ResearchEvidenceRead)
async def get_evidence(
    workspace_id: UUID,
    evidence_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets details for a specific research evidence record."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ResearchService(db)
    return await service.get_evidence(evidence_id, workspace_id)


@router.get("/evidence/{evidence_id}/export")
async def export_evidence(
    workspace_id: UUID,
    evidence_id: UUID,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Exports research evidence log in JSON or CSV format."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ResearchService(db)
    content = await service.export_evidence(evidence_id, workspace_id, export_format=format)
    
    media_type = "text/csv" if format == "csv" else "application/json"
    filename = f"evidence_{evidence_id}.{format}"
    headers = {"Content-Disposition": f"attachment; filename={filename}"}
    return Response(content=content, media_type=media_type, headers=headers)


@router.get("/snapshots", response_model=List[ReproducibilitySnapshotRead])
async def list_snapshots(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists reproducibility snapshots in a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ResearchService(db)
    return await service.list_snapshots(workspace_id)
