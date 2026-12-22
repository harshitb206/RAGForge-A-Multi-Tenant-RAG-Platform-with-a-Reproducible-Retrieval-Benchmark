import os
import sys
from typing import Dict, List, Optional
import torch
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.logging import logger
from app.providers.base import EmbeddingProvider


class LocalEmbeddingProvider(EmbeddingProvider):
    """Local embedding generator powered by SentenceTransformers and PyTorch MPS/CPU.

    Optional ``query_prefix`` / ``document_prefix`` support models trained with task prefixes
    (e5: "query: " / "passage: "; bge: a retrieval instruction on queries only). Vectors from
    different models are not comparable, so a collection must be re-indexed after changing models.
    """

    # One loaded model per (name, max_seq_length): several providers can coexist in one process.
    _models: Dict[tuple, SentenceTransformer] = {}

    def __init__(
        self,
        model_name: Optional[str] = None,
        query_prefix: Optional[str] = None,
        document_prefix: Optional[str] = None,
        max_seq_length: Optional[int] = None,
    ):
        self.model_name = model_name or settings.SENTENCE_TRANSFORMER_MODEL
        self.query_prefix = settings.EMBEDDING_QUERY_PREFIX if query_prefix is None else query_prefix
        self.document_prefix = settings.EMBEDDING_DOCUMENT_PREFIX if document_prefix is None else document_prefix
        self.max_seq_length = settings.EMBEDDING_MAX_SEQ_LENGTH if max_seq_length is None else max_seq_length
        self._device = self._detect_device()

    def _detect_device(self) -> str:
        if "pytest" in sys.modules or os.environ.get("PYTEST_CURRENT_TEST") or getattr(settings, "ENVIRONMENT", "") == "testing":
            return "cpu"
        if torch.backends.mps.is_available():
            logger.info("using_apple_silicon_mps_acceleration")
            return "mps"
        elif torch.cuda.is_available():
            return "cuda"
        return "cpu"

    def _get_model(self) -> SentenceTransformer:
        key = (self.model_name, self.max_seq_length, self._device)
        model = LocalEmbeddingProvider._models.get(key)
        if model is None:
            logger.info("loading_sentence_transformer_model", model=self.model_name, device=self._device)
            model = SentenceTransformer(self.model_name, device=self._device)
            if self.max_seq_length:
                model.max_seq_length = self.max_seq_length
            LocalEmbeddingProvider._models[key] = model
        return model

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        model = self._get_model()
        embeddings = model.encode([self.document_prefix + t for t in texts], batch_size=32, show_progress_bar=False, convert_to_numpy=True)
        return embeddings.tolist()

    async def embed_query(self, text: str) -> List[float]:
        if not text:
            return [0.0] * self.get_dimension()
        model = self._get_model()
        embedding = model.encode(self.query_prefix + text, show_progress_bar=False, convert_to_numpy=True)
        return embedding.tolist()

    def get_dimension(self) -> int:
        model = self._get_model()
        return model.get_sentence_embedding_dimension() or 384
