"""Embedding-model presets for the benchmark.

Each preset records the model name plus the task prefixes and sequence length that model was
trained with. Using a model without its prefixes silently lowers retrieval quality, which is why
they live next to the name instead of being left to the caller.
"""
from __future__ import annotations

from typing import Any, Dict

BGE_QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

EMBEDDING_PRESETS: Dict[str, Dict[str, Any]] = {
    # The model RAGForge ships with. MiniLM truncates input at 256 tokens.
    "minilm": {"model_name": "all-MiniLM-L6-v2"},
    "bge-small": {"model_name": "BAAI/bge-small-en-v1.5", "query_prefix": BGE_QUERY_INSTRUCTION, "max_seq_length": 512},
    "bge-base": {"model_name": "BAAI/bge-base-en-v1.5", "query_prefix": BGE_QUERY_INSTRUCTION, "max_seq_length": 512},
    "e5-small": {"model_name": "intfloat/e5-small-v2", "query_prefix": "query: ", "document_prefix": "passage: ", "max_seq_length": 512},
    "e5-base": {"model_name": "intfloat/e5-base-v2", "query_prefix": "query: ", "document_prefix": "passage: ", "max_seq_length": 512},
}


def make_embedder(preset: str):
    """Build a LocalEmbeddingProvider for a preset (imports torch lazily)."""
    from app.providers.embeddings.sentence_transformers import LocalEmbeddingProvider

    if preset not in EMBEDDING_PRESETS:
        raise ValueError(f"Unknown embedding preset {preset!r}; choose from {sorted(EMBEDDING_PRESETS)}")
    return LocalEmbeddingProvider(**EMBEDDING_PRESETS[preset])


def env_lines(preset: str) -> list[str]:
    """The .env lines that make the app use a preset."""
    cfg = EMBEDDING_PRESETS[preset]
    lines = [f"SENTENCE_TRANSFORMER_MODEL={cfg['model_name']}"]
    if cfg.get("query_prefix"):
        lines.append(f'EMBEDDING_QUERY_PREFIX="{cfg["query_prefix"]}"')
    if cfg.get("document_prefix"):
        lines.append(f'EMBEDDING_DOCUMENT_PREFIX="{cfg["document_prefix"]}"')
    if cfg.get("max_seq_length"):
        lines.append(f"EMBEDDING_MAX_SEQ_LENGTH={cfg['max_seq_length']}")
    return lines
