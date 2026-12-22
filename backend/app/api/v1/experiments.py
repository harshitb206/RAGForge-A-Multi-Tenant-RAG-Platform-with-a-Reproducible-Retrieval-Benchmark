from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.experiment import (
    ExperimentCreate,
    ExperimentRead,
    ExperimentRunCreate,
    ExperimentRunRead,
)
from app.services.experiment_service import ExperimentService
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces/{workspace_id}/experiments", tags=["Research Experiments"])


@router.post("", response_model=ExperimentRead, status_code=status.HTTP_201_CREATED)
async def create_experiment(
    workspace_id: UUID,
    req: ExperimentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Creates a new research experiment."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ExperimentService(db)
    return await service.create_experiment(req, workspace_id)


@router.get("", response_model=List[ExperimentRead])
async def list_experiments(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists research experiments in a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ExperimentService(db)
    return await service.list_experiments(workspace_id)


@router.get("/{experiment_id}", response_model=ExperimentRead)
async def get_experiment(
    workspace_id: UUID,
    experiment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets details for an experiment and its runs."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ExperimentService(db)
    return await service.get_experiment(experiment_id, workspace_id)


@router.post("/{experiment_id}/run", response_model=ExperimentRunRead, status_code=status.HTTP_201_CREATED)
async def run_experiment(
    workspace_id: UUID,
    experiment_id: UUID,
    req: ExperimentRunCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Launches an experiment run by evaluating against ground-truth dataset via EvaluationRunner."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = ExperimentService(db)
    return await service.run_experiment(experiment_id, req, workspace_id, current_user)
