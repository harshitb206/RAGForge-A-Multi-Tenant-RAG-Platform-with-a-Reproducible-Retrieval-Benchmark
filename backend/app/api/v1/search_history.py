from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_db
from app.models.query_log import QueryLog
from app.models.user import User
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces/{workspace_id}/search-history", tags=["Search History"])


@router.get("")
async def get_search_history(
    workspace_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    strategy: Optional[str] = Query(default=None),
    min_latency_ms: Optional[float] = Query(default=None),
    max_latency_ms: Optional[float] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Retrieves paginated and filtered historical queries executed within a workspace."""
    ws_service = WorkspaceService(db)
    await ws_service.get_workspace(workspace_id, current_user)

    stmt = select(QueryLog).where(QueryLog.workspace_id == workspace_id)

    if strategy:
        stmt = stmt.where(QueryLog.retrieval_strategy == strategy)
    if min_latency_ms is not None:
        stmt = stmt.where(QueryLog.total_latency_ms >= min_latency_ms)
    if max_latency_ms is not None:
        stmt = stmt.where(QueryLog.total_latency_ms <= max_latency_ms)
    if start_date:
        try:
            dt_start = datetime.fromisoformat(start_date)
            stmt = stmt.where(QueryLog.created_at >= dt_start)
        except ValueError:
            pass
    if end_date:
        try:
            dt_end = datetime.fromisoformat(end_date)
            stmt = stmt.where(QueryLog.created_at <= dt_end)
        except ValueError:
            pass

    stmt = stmt.order_by(QueryLog.created_at.desc()).offset(offset).limit(limit)
    res = await db.execute(stmt)
    logs = res.scalars().all()

    results = []
    for q in logs:
        results.append({
            "id": str(q.id),
            "workspace_id": str(q.workspace_id),
            "user_id": str(q.user_id),
            "query": q.query,
            "retrieval_strategy": q.retrieval_strategy,
            "reranking_enabled": q.reranking_enabled,
            "total_latency_ms": q.total_latency_ms,
            "retrieved_chunks": q.retrieved_chunks,
            "cache_hit": q.cache_hit,
            "cache_type": q.cache_type,
            "created_at": q.created_at.isoformat() if q.created_at else None,
        })
    return results
