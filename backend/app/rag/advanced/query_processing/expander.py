import time
from typing import List, Optional
from app.core.config import settings
from app.core.logging import logger
from app.providers.llm.factory import get_llm_provider
from app.rag.advanced.types import QueryExpansionResult

EXPANSION_SYSTEM_PROMPT = (
    "You are an expert search query expansion assistant. "
    "Given a user's search query, generate up to N alternative queries or sub-aspect search queries that capture related concepts, synonyms, or technical variations. "
    "Output EACH query on a NEW line without numbers, bullet points, or quotes. "
    "Include the original query intent."
)


class QueryExpander:
    """Query Expansion module using LLM provider abstraction."""

    def __init__(self, provider_name: Optional[str] = None):
        self.provider_name = provider_name or settings.LLM_PROVIDER

    async def expand(self, query: str, count: Optional[int] = None) -> QueryExpansionResult:
        """Generates N query expansion variations while preserving the original query."""
        start_time = time.perf_counter()
        clean_query = query.strip()
        num_expansions = min(count or settings.QUERY_EXPANSION_COUNT, 10)

        if not clean_query or num_expansions <= 0:
            return QueryExpansionResult(
                original_query=query,
                expanded_queries=[clean_query] if clean_query else [],
                expansion_count=1 if clean_query else 0,
                expansion_latency_ms=0.0,
            )

        try:
            llm = get_llm_provider(self.provider_name)
            user_prompt = f"Generate {num_expansions} search query variations for: '{clean_query}'"
            response = await llm.generate(prompt=user_prompt, system_prompt=EXPANSION_SYSTEM_PROMPT)

            raw_lines = response.content.strip().split("\n")
            generated: List[str] = [clean_query]

            for line in raw_lines:
                cleaned_line = line.strip()
                # Strip leading numbers like '1. ', '- ', etc.
                if cleaned_line and (cleaned_line[0].isdigit() or cleaned_line.startswith("-") or cleaned_line.startswith("*")):
                    cleaned_line = cleaned_line.lstrip("0123456789.-* ").strip()
                if cleaned_line and cleaned_line.startswith('"') and cleaned_line.endswith('"'):
                    cleaned_line = cleaned_line[1:-1].strip()

                if cleaned_line and cleaned_line not in generated:
                    generated.append(cleaned_line)

            # Limit total expansions
            final_queries = generated[: num_expansions + 1]
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

            logger.info(
                "query_expansion_completed",
                original_query=clean_query,
                expansion_count=len(final_queries),
                expanded_queries=final_queries,
                latency_ms=elapsed_ms,
            )

            return QueryExpansionResult(
                original_query=clean_query,
                expanded_queries=final_queries,
                expansion_count=len(final_queries),
                expansion_latency_ms=elapsed_ms,
            )
        except Exception as e:
            logger.error("query_expansion_failed", original_query=clean_query, error=str(e))

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return QueryExpansionResult(
            original_query=clean_query,
            expanded_queries=[clean_query],
            expansion_count=1,
            expansion_latency_ms=elapsed_ms,
        )
