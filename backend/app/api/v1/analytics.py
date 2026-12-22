from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsOverview,
    FeedbackAnalytics,
    LatencyAnalytics,
    RetrievalAnalytics,
)
from app.services.analytics_service import AnalyticsService
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces/{workspace_id}/analytics", tags=["Analytics & Telemetry"])


@router.get("/overview", response_model=AnalyticsOverview)
async def get_analytics_overview(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets high-level workspace analytics overview (queries, documents, conversations, API keys, cache hit rate)."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = AnalyticsService(db)
    return await service.get_overview(workspace_id)


@router.get("/retrieval", response_model=RetrievalAnalytics)
async def get_retrieval_analytics(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets breakdown of retrieval strategies and feature usages across workspace query history."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = AnalyticsService(db)
    return await service.get_retrieval_analytics(workspace_id)


@router.get("/latency", response_model=LatencyAnalytics)
async def get_latency_analytics(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets detailed latency percentiles (mean, median/p50, p95) broken down by pipeline stage."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = AnalyticsService(db)
    return await service.get_latency_analytics(workspace_id)


@router.get("/feedback", response_model=FeedbackAnalytics)
async def get_feedback_analytics(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Gets user answer feedback metrics and satisfaction breakdown."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)
    service = AnalyticsService(db)
    return await service.get_feedback_analytics(workspace_id)
