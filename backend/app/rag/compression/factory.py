from typing import Optional
from app.core.config import settings
from app.rag.compression.base import BaseContextCompressor
from app.rag.compression.compressor import LocalContextCompressor


def get_compressor(provider: Optional[str] = None) -> BaseContextCompressor:
    prov = (provider or settings.CONTEXT_COMPRESSION_PROVIDER).lower().strip()
    if prov in ("local", "deterministic", "default"):
        return LocalContextCompressor()
    else:
        # Fallback to local compressor
        return LocalContextCompressor()
