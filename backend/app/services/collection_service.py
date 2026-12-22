from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.collection import Collection
from app.models.document import Document
from app.schemas.collection import CollectionCreate, CollectionRead, CollectionUpdate


class CollectionService:
    """Service managing workspace Document Collections."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_collection(
        self, req: CollectionCreate, workspace_id: UUID
    ) -> CollectionRead:
        collection = Collection(
            workspace_id=workspace_id,
            name=req.name,
            description=req.description,
        )
        self.db.add(collection)
        await self.db.commit()
        await self.db.refresh(collection)
        return CollectionRead.model_validate(collection)

    async def list_collections(self, workspace_id: UUID) -> List[CollectionRead]:
        stmt = (
            select(Collection, func.count(Document.id).label("doc_count"))
            .outerjoin(Document, Collection.id == Document.collection_id)
            .where(Collection.workspace_id == workspace_id)
            .group_by(Collection.id)
            .order_by(Collection.created_at.desc())
        )
        res = await self.db.execute(stmt)
        results = []
        for col, count in res.all():
            read_item = CollectionRead.model_validate(col)
            read_item.document_count = count
            results.append(read_item)
        return results

    async def get_collection(self, collection_id: UUID, workspace_id: UUID) -> CollectionRead:
        stmt = select(Collection).where(
            Collection.id == collection_id, Collection.workspace_id == workspace_id
        )
        res = await self.db.execute(stmt)
        collection = res.scalar_one_or_none()
        if not collection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collection not found or access denied.",
            )
        
        doc_stmt = select(func.count(Document.id)).where(Document.collection_id == collection_id)
        doc_res = await self.db.execute(doc_stmt)
        count = doc_res.scalar() or 0

        read_item = CollectionRead.model_validate(collection)
        read_item.document_count = count
        return read_item

    async def update_collection(
        self, collection_id: UUID, req: CollectionUpdate, workspace_id: UUID
    ) -> CollectionRead:
        stmt = select(Collection).where(
            Collection.id == collection_id, Collection.workspace_id == workspace_id
        )
        res = await self.db.execute(stmt)
        collection = res.scalar_one_or_none()
        if not collection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collection not found or access denied.",
            )

        if req.name is not None:
            collection.name = req.name
        if req.description is not None:
            collection.description = req.description

        await self.db.commit()
        await self.db.refresh(collection)
        return await self.get_collection(collection_id, workspace_id)

    async def delete_collection(self, collection_id: UUID, workspace_id: UUID) -> None:
        stmt = select(Collection).where(
            Collection.id == collection_id, Collection.workspace_id == workspace_id
        )
        res = await self.db.execute(stmt)
        collection = res.scalar_one_or_none()
        if not collection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collection not found or access denied.",
            )

        await self.db.delete(collection)
        await self.db.commit()
        from app.rag.retrieval.bm25 import invalidate_bm25_cache
        invalidate_bm25_cache(workspace_id)

    async def assign_documents(
        self, collection_id: UUID, document_ids: List[UUID], workspace_id: UUID
    ) -> None:
        """Assigns documents to collection after validating workspace ownership."""
        await self.get_collection(collection_id, workspace_id)

        # Ensure all documents belong to workspace
        doc_stmt = select(Document.id).where(
            Document.id.in_(document_ids), Document.workspace_id == workspace_id
        )
        doc_res = await self.db.execute(doc_stmt)
        valid_ids = doc_res.scalars().all()

        if len(valid_ids) != len(document_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more documents do not belong to current workspace.",
            )

        upd_stmt = (
            update(Document)
            .where(Document.id.in_(valid_ids), Document.workspace_id == workspace_id)
            .values(collection_id=collection_id)
        )
        await self.db.execute(upd_stmt)
        await self.db.commit()
        from app.rag.retrieval.bm25 import invalidate_bm25_cache
        invalidate_bm25_cache(workspace_id)
