import os
import sys
from typing import List, Optional
import torch
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.logging import logger
from app.providers.base import EmbeddingProvider


class LocalEmbeddingProvider(EmbeddingProvider):
    """Local embedding generator powered by SentenceTransformers and PyTorch MPS/CPU."""

    _model_instance: Optional[SentenceTransformer] = None

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.SENTENCE_TRANSFORMER_MODEL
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
        if LocalEmbeddingProvider._model_instance is None:
            logger.info("loading_sentence_transformer_model", model=self.model_name, device=self._device)
            LocalEmbeddingProvider._model_instance = SentenceTransformer(
                self.model_name,
                device=self._device,
            )
        return LocalEmbeddingProvider._model_instance

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        model = self._get_model()
        embeddings = model.encode(texts, batch_size=32, show_progress_bar=False, convert_to_numpy=True)
        return embeddings.tolist()

    async def embed_query(self, text: str) -> List[float]:
        if not text:
            return [0.0] * self.get_dimension()
        model = self._get_model()
        embedding = model.encode(text, show_progress_bar=False, convert_to_numpy=True)
        return embedding.tolist()

    def get_dimension(self) -> int:
        model = self._get_model()
        return model.get_sentence_embedding_dimension() or 384
