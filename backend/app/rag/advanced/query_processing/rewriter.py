import time
from typing import Optional
from app.core.config import settings
from app.core.logging import logger
from app.providers.llm.factory import get_llm_provider
from app.rag.advanced.types import QueryRewriteResult

REWRITE_SYSTEM_PROMPT = (
    "You are an expert search query reformulator for a technical RAG search engine. "
    "Your goal is to rewrite the user's input query into a self-contained, clear, and explicit search query "
    "that maximizes information retrieval from technical documents. "
    "Preserve core entity names, technical terms, and intent. "
    "Do NOT answer the question. Output ONLY the rewritten search query text without quotes or explanations."
)


class QueryRewriter:
    """Query Rewriting module using LLM provider abstraction."""

    def __init__(self, provider_name: Optional[str] = None):
        self.provider_name = provider_name or settings.LLM_PROVIDER

    async def rewrite(self, query: str) -> QueryRewriteResult:
        """Rewrites ambiguous or underspecified queries into explicit search queries."""
        start_time = time.perf_counter()
        clean_query = query.strip()
        if not clean_query:
            return QueryRewriteResult(
                original_query=query,
                rewritten_query=query,
                rewritten=False,
                transformation_latency_ms=0.0,
                provider=self.provider_name,
            )

        try:
            llm = get_llm_provider(self.provider_name)
            user_prompt = f"Original Query: {clean_query}\n\nRewritten Search Query:"
            response = await llm.generate(prompt=user_prompt, system_prompt=REWRITE_SYSTEM_PROMPT)
            
            rewritten_text = response.content.strip()
            # Clean quotes if wrapped by LLM
            if rewritten_text.startswith('"') and rewritten_text.endswith('"'):
                rewritten_text = rewritten_text[1:-1].strip()

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

            if rewritten_text and rewritten_text != clean_query:
                logger.info(
                    "query_rewriting_completed",
                    original_query=clean_query,
                    rewritten_query=rewritten_text,
                    latency_ms=elapsed_ms,
                    provider=response.provider,
                )
                return QueryRewriteResult(
                    original_query=clean_query,
                    rewritten_query=rewritten_text,
                    rewritten=True,
                    transformation_latency_ms=elapsed_ms,
                    provider=response.provider,
                )
        except Exception as e:
            logger.error("query_rewriting_failed", original_query=clean_query, error=str(e))

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        # Safe fallback: return original query
        return QueryRewriteResult(
            original_query=clean_query,
            rewritten_query=clean_query,
            rewritten=False,
            transformation_latency_ms=elapsed_ms,
            provider=self.provider_name,
        )
