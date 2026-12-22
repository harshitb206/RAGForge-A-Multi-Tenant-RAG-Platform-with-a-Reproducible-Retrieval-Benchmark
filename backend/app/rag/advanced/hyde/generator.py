import time
from typing import Optional
from app.core.config import settings
from app.core.logging import logger
from app.providers.llm.factory import get_llm_provider
from app.rag.advanced.types import HyDEResult

HYDE_SYSTEM_PROMPT = (
    "You are an AI research assistant tasked with writing a hypothetical reference document passage. "
    "Given a user query, generate a detailed, clear, hypothetical passage or document section that directly answers the query. "
    "Focus on technical accuracy, relevant terminology, and realistic passage structure. "
    "Output ONLY the hypothetical document text without intro, quotes, or conversational meta-commentary."
)


class HyDEGenerator:
    """Hypothetical Document Generator for HyDE retrieval assistance."""

    def __init__(self, provider_name: Optional[str] = None):
        self.provider_name = provider_name or settings.LLM_PROVIDER

    async def generate_hypothetical_document(self, query: str) -> HyDEResult:
        """Generates a hypothetical document passage to aid dense vector retrieval."""
        start_time = time.perf_counter()
        clean_query = query.strip()
        if not clean_query:
            return HyDEResult(
                query=query,
                hypothetical_document="",
                document_length=0,
                generation_latency_ms=0.0,
                provider=self.provider_name,
                used_for_retrieval=False,
            )

        try:
            llm = get_llm_provider(self.provider_name)
            user_prompt = f"Write a detailed hypothetical document section for: '{clean_query}'"
            response = await llm.generate(prompt=user_prompt, system_prompt=HYDE_SYSTEM_PROMPT)

            hypo_doc = response.content.strip()
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

            if hypo_doc:
                logger.info(
                    "hyde_generation_completed",
                    query=clean_query,
                    document_length=len(hypo_doc),
                    latency_ms=elapsed_ms,
                    provider=response.provider,
                )
                return HyDEResult(
                    query=clean_query,
                    hypothetical_document=hypo_doc,
                    document_length=len(hypo_doc),
                    generation_latency_ms=elapsed_ms,
                    provider=response.provider,
                    used_for_retrieval=True,
                )
        except Exception as e:
            logger.error("hyde_generation_failed", query=clean_query, error=str(e))

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return HyDEResult(
            query=clean_query,
            hypothetical_document="",
            document_length=0,
            generation_latency_ms=elapsed_ms,
            provider=self.provider_name,
            used_for_retrieval=False,
        )
