from typing import Optional
from fastapi import HTTPException, status
from app.core.config import settings
from app.rag.reranking.base import BaseReranker
from app.rag.reranking.cross_encoder import LocalCrossEncoderReranker
from app.rag.reranking.noop import NoOpReranker


def get_reranker(provider: Optional[str] = None) -> BaseReranker:
    """Factory function returning configured or requested reranker instance."""
    prov_str = str(provider or settings.RERANKER_PROVIDER).lower().strip()

    if prov_str in ["local", "cross_encoder", "cross-encoder"]:
        return LocalCrossEncoderReranker()
    elif prov_str in ["none", "noop", "disabled"]:
        return NoOpReranker()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported reranker provider '{prov_str}'. Supported options: 'local', 'noop'.",
        )
