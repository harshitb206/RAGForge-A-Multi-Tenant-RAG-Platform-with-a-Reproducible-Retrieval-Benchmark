import copy
from typing import List, Optional
import torch
from app.core.config import settings
from app.core.logging import logger
from app.rag.reranking.base import BaseReranker
from app.rag.retrieval.types import RetrievedChunk


def resolve_device(requested_device: str = "auto") -> str:
    """Detects available hardware accelerator (MPS, CUDA) or defaults to CPU."""
    dev_str = (requested_device or "auto").lower().strip()
    if dev_str != "auto":
        return dev_str
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


class LocalCrossEncoderReranker(BaseReranker):
    """Local Cross-Encoder candidate reranker using sentence-transformers CrossEncoder."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        device: Optional[str] = None,
    ):
        self.model_name = model_name or settings.CROSS_ENCODER_MODEL
        self.device_setting = device or settings.RERANKER_DEVICE
        self._model = None

    _shared_model = None
    _shared_model_name = None
    _shared_device = None

    def _load_model(self):
        """Lazy loading of the CrossEncoder model with class-level singleton caching."""
        resolved_dev = resolve_device(self.device_setting)
        if (
            LocalCrossEncoderReranker._shared_model is None
            or LocalCrossEncoderReranker._shared_model_name != self.model_name
            or LocalCrossEncoderReranker._shared_device != resolved_dev
        ):
            logger.info(
                "loading_cross_encoder_model",
                model_name=self.model_name,
                device=resolved_dev,
            )
            from sentence_transformers import CrossEncoder
            LocalCrossEncoderReranker._shared_model = CrossEncoder(self.model_name, device=resolved_dev)
            LocalCrossEncoderReranker._shared_model_name = self.model_name
            LocalCrossEncoderReranker._shared_device = resolved_dev
        self._model = LocalCrossEncoderReranker._shared_model
        return self._model

    def rerank(
        self,
        query: str,
        chunks: List[RetrievedChunk],
        top_k: int = 5,
    ) -> List[RetrievedChunk]:
        """Scores candidate (query, chunk.text) pairs, orders descending, and assigns rerank metadata."""
        if not chunks or top_k <= 0 or not query.strip():
            return []

        # 1. Build (query, chunk.text) input pairs
        pairs = [(query, chunk.text) for chunk in chunks]

        # 2. Predict relevance scores
        try:
            model = self._load_model()
            raw_scores = model.predict(pairs)
        except Exception as e:
            logger.error("cross_encoder_prediction_error", error=str(e))
            # Fallback: preserve original candidates without crashing
            return chunks[:top_k]

        if hasattr(raw_scores, "tolist"):
            scores = raw_scores.tolist()
        elif isinstance(raw_scores, (list, tuple)):
            scores = list(raw_scores)
        else:
            scores = [float(raw_scores)]

        # 3. Attach rerank_score to copies of RetrievedChunks
        scored_chunks: List[RetrievedChunk] = []
        for idx, chunk in enumerate(chunks):
            # Create a copy so original object is not mutated destructively
            c_copy = chunk.model_copy()
            c_copy.rerank_score = round(float(scores[idx]), 4)
            scored_chunks.append(c_copy)

        # 4. Sort descending by rerank_score
        scored_chunks.sort(key=lambda c: c.rerank_score if c.rerank_score is not None else -999.0, reverse=True)

        # 5. Assign 1-based rerank_rank and truncate to top_k
        final_chunks: List[RetrievedChunk] = []
        for rank, chunk in enumerate(scored_chunks[:top_k], start=1):
            chunk.rerank_rank = rank
            final_chunks.append(chunk)

        logger.info(
            "cross_encoder_reranking_completed",
            input_candidate_count=len(chunks),
            output_count=len(final_chunks),
            top_k=top_k,
        )

        return final_chunks
