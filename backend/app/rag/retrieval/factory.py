from typing import Optional, Union
from fastapi import HTTPException, status
from app.core.config import settings
from app.rag.retrieval.bm25 import BM25Retriever
from app.rag.retrieval.dense import DenseRetriever
from app.rag.retrieval.hybrid import HybridRetriever
from app.rag.retrieval.types import RetrievalStrategy


def get_retriever(
    strategy: Optional[Union[str, RetrievalStrategy]] = None,
) -> Union[DenseRetriever, BM25Retriever, HybridRetriever]:
    """Factory function returning the configured or requested retriever instance."""
    strat_str = str(strategy.value if isinstance(strategy, RetrievalStrategy) else (strategy or settings.RETRIEVAL_STRATEGY)).lower().strip()

    if strat_str == RetrievalStrategy.DENSE.value:
        return DenseRetriever()
    elif strat_str == RetrievalStrategy.BM25.value:
        return BM25Retriever()
    elif strat_str == RetrievalStrategy.HYBRID.value:
        return HybridRetriever()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid retrieval strategy '{strat_str}'. Supported options: 'dense', 'bm25', 'hybrid'.",
        )
