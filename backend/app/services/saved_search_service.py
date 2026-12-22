from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.saved_search import SavedSearch
from app.models.user import User
from app.schemas.saved_search import SavedSearchCreate, SavedSearchRead, SavedSearchUpdate


class SavedSearchService:
    """Service managing Saved Searches."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_saved_search(
        self, req: SavedSearchCreate, workspace_id: UUID, current_user: User
    ) -> SavedSearchRead:
        saved_search = SavedSearch(
            workspace_id=workspace_id,
            user_id=current_user.id,
            name=req.name,
            query=req.query,
            retrieval_strategy=req.retrieval_strategy or "hybrid",
            reranking_enabled=req.reranking_enabled or False,
            compression_enabled=req.compression_enabled or False,
            verification_enabled=req.verification_enabled or False,
            advanced_rag_config=req.advanced_rag_config,
            collection_id=req.collection_id,
        )
        self.db.add(saved_search)
        await self.db.commit()
        await self.db.refresh(saved_search)
        return SavedSearchRead.model_validate(saved_search)

    async def list_saved_searches(
        self, workspace_id: UUID, current_user: User
    ) -> List[SavedSearchRead]:
        stmt = (
            select(SavedSearch)
            .where(SavedSearch.workspace_id == workspace_id)
            .order_by(SavedSearch.updated_at.desc())
        )
        res = await self.db.execute(stmt)
        searches = res.scalars().all()
        return [SavedSearchRead.model_validate(s) for s in searches]

    async def get_saved_search(
        self, search_id: UUID, workspace_id: UUID
    ) -> SavedSearch:
        stmt = select(SavedSearch).where(
            SavedSearch.id == search_id, SavedSearch.workspace_id == workspace_id
        )
        res = await self.db.execute(stmt)
        search = res.scalar_one_or_none()
        if not search:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Saved search not found or access denied.",
            )
        return search

    async def update_saved_search(
        self, search_id: UUID, req: SavedSearchUpdate, workspace_id: UUID
    ) -> SavedSearchRead:
        search = await self.get_saved_search(search_id, workspace_id)

        if req.name is not None:
            search.name = req.name
        if req.query is not None:
            search.query = req.query
        if req.retrieval_strategy is not None:
            search.retrieval_strategy = req.retrieval_strategy
        if req.reranking_enabled is not None:
            search.reranking_enabled = req.reranking_enabled
        if req.compression_enabled is not None:
            search.compression_enabled = req.compression_enabled
        if req.verification_enabled is not None:
            search.verification_enabled = req.verification_enabled
        if req.advanced_rag_config is not None:
            search.advanced_rag_config = req.advanced_rag_config
        if req.collection_id is not None:
            search.collection_id = req.collection_id

        await self.db.commit()
        await self.db.refresh(search)
        return SavedSearchRead.model_validate(search)

    async def delete_saved_search(self, search_id: UUID, workspace_id: UUID) -> None:
        search = await self.get_saved_search(search_id, workspace_id)
        await self.db.delete(search)
        await self.db.commit()
