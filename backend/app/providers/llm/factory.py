from typing import Optional
from fastapi import HTTPException, status
from app.core.config import settings
from app.providers.llm.base import LLMProvider
from app.providers.llm.gemini import GeminiLLMProvider
from app.providers.llm.mock import MockLLMProvider
from app.providers.llm.openai import OpenAILLMProvider


def get_llm_provider(provider_type: Optional[str] = None) -> LLMProvider:
    """Factory for instantiating LLM provider based on settings or explicit override."""
    name = (provider_type or settings.LLM_PROVIDER).lower().strip()

    if name == "mock":
        return MockLLMProvider()
    elif name == "openai":
        return OpenAILLMProvider()
    elif name == "gemini":
        return GeminiLLMProvider()
    else:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unsupported LLM provider '{name}'. Configured LLM_PROVIDER must be one of: 'mock', 'openai', 'gemini'.",
        )
