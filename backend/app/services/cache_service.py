from datetime import datetime, timedelta, timezone
import hashlib
import json
import numpy as np
from typing import Any, Dict, Optional, Tuple
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logging import logger
from app.models.cache_entry import CacheEntry
from app.providers.embeddings.sentence_transformers import LocalEmbeddingProvider


class CacheService:
    """Semantic and exact response cache service with configuration fingerprinting & workspace isolation."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedder = LocalEmbeddingProvider()

    @staticmethod
    def compute_config_fingerprint(
        workspace_id: UUID,
        collection_id: Optional[UUID],
        retrieval_strategy: Optional[str],
        reranking_enabled: Optional[bool],
        compression_enabled: Optional[bool],
        verification_enabled: Optional[bool],
        advanced_rag_config: Optional[Any] = None,
    ) -> str:
        """Computes a deterministic SHA-256 fingerprint hash for RAG query configuration identity."""
        raw_dict = {
            "workspace_id": str(workspace_id),
            "collection_id": str(collection_id) if collection_id else None,
            "retrieval_strategy": str(retrieval_strategy or "dense").lower(),
            "reranking_enabled": bool(reranking_enabled),
            "compression_enabled": bool(compression_enabled),
            "verification_enabled": bool(verification_enabled),
            "advanced_rag_config": repr(advanced_rag_config) if advanced_rag_config else None,
            "embedding_model": settings.SENTENCE_TRANSFORMER_MODEL,
            "llm_provider": settings.LLM_PROVIDER,
            "llm_model": settings.GEMINI_MODEL,
        }
        raw_bytes = json.dumps(raw_dict, sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw_bytes).hexdigest()

    async def get(
        self,
        query: str,
        workspace_id: UUID,
        collection_id: Optional[UUID] = None,
        retrieval_strategy: Optional[str] = None,
        reranking_enabled: Optional[bool] = None,
        compression_enabled: Optional[bool] = None,
        verification_enabled: Optional[bool] = None,
        advanced_rag_config: Optional[Any] = None,
    ) -> Optional[Tuple[Dict[str, Any], str]]:
        """Performs exact and semantic cache lookup. Returns (response_json, cache_type) if hit, else None."""
        if not getattr(settings, "SEMANTIC_CACHE_ENABLED", False):
            return None

        clean_query = query.strip()
        config_fp = self.compute_config_fingerprint(
            workspace_id=workspace_id,
            collection_id=collection_id,
            retrieval_strategy=retrieval_strategy,
            reranking_enabled=reranking_enabled,
            compression_enabled=compression_enabled,
            verification_enabled=verification_enabled,
            advanced_rag_config=advanced_rag_config,
        )

        now_utc = datetime.now(timezone.utc)

        # 1. Exact Match Lookup
        stmt = select(CacheEntry).where(
            CacheEntry.workspace_id == workspace_id,
            CacheEntry.config_fingerprint == config_fp,
            CacheEntry.query_text == clean_query,
            CacheEntry.expires_at > now_utc,
        )
        res = await self.db.execute(stmt)
        exact_entry = res.scalar_one_or_none()

        if exact_entry:
            exact_entry.hit_count += 1
            await self.db.commit()
            logger.info("cache_hit_exact", workspace_id=str(workspace_id), query=clean_query)
            return (exact_entry.response_json, "exact")

        # 2. Semantic Match Lookup
        cand_stmt = select(CacheEntry).where(
            CacheEntry.workspace_id == workspace_id,
            CacheEntry.config_fingerprint == config_fp,
            CacheEntry.expires_at > now_utc,
        )
        cand_res = await self.db.execute(cand_stmt)
        candidates = cand_res.scalars().all()

        if not candidates:
            return None

        # Embed query text
        query_vec_list = await self.embedder.embed_query(clean_query)
        query_vec = np.array(query_vec_list, dtype=np.float32)
        norm_q = np.linalg.norm(query_vec)
        if norm_q == 0:
            return None
        query_vec_norm = query_vec / norm_q

        threshold = getattr(settings, "SEMANTIC_CACHE_THRESHOLD", 0.92)

        best_entry = None
        best_sim = 0.0

        for cand in candidates:
            if not cand.query_vector or "vector" not in cand.query_vector:
                continue
            cand_vec = np.array(cand.query_vector["vector"], dtype=np.float32)
            norm_c = np.linalg.norm(cand_vec)
            if norm_c == 0:
                continue
            sim = float(np.dot(query_vec_norm, cand_vec / norm_c))
            if sim >= threshold and sim > best_sim:
                best_sim = sim
                best_entry = cand

        if best_entry:
            best_entry.hit_count += 1
            await self.db.commit()
            logger.info(
                "cache_hit_semantic",
                workspace_id=str(workspace_id),
                similarity=best_sim,
                query=clean_query,
            )
            return (best_entry.response_json, "semantic")

        return None

    async def put(
        self,
        query: str,
        response_json: Dict[str, Any],
        workspace_id: UUID,
        collection_id: Optional[UUID] = None,
        retrieval_strategy: Optional[str] = None,
        reranking_enabled: Optional[bool] = None,
        compression_enabled: Optional[bool] = None,
        verification_enabled: Optional[bool] = None,
        advanced_rag_config: Optional[Any] = None,
    ) -> None:
        """Stores a new query response entry in cache."""
        if not getattr(settings, "SEMANTIC_CACHE_ENABLED", False):
            return

        clean_query = query.strip()
        config_fp = self.compute_config_fingerprint(
            workspace_id=workspace_id,
            collection_id=collection_id,
            retrieval_strategy=retrieval_strategy,
            reranking_enabled=reranking_enabled,
            compression_enabled=compression_enabled,
            verification_enabled=verification_enabled,
            advanced_rag_config=advanced_rag_config,
        )

        query_vec_list = await self.embedder.embed_query(clean_query)
        ttl = getattr(settings, "SEMANTIC_CACHE_TTL_SECONDS", 3600)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)

        entry = CacheEntry(
            workspace_id=workspace_id,
            collection_id=collection_id,
            config_fingerprint=config_fp,
            query_text=clean_query,
            query_vector={"vector": query_vec_list},
            response_json=response_json,
            hit_count=0,
            cache_type="exact",
            expires_at=expires_at,
        )
        self.db.add(entry)
        await self.db.commit()
        logger.info("cache_entry_stored", workspace_id=str(workspace_id), query=clean_query)
