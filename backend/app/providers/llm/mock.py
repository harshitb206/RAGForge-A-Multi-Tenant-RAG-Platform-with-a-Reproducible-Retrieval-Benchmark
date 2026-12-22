import re
from typing import Optional
from app.providers.llm.base import LLMProvider, LLMResponse


class MockLLMProvider(LLMProvider):
    """Deterministic mock LLM provider for local testing and development."""

    def __init__(self, model: str = "mock-baseline-v1"):
        self._model = model

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> LLMResponse:
        # Extract user query and context if formatted cleanly
        context_match = re.search(r"CONTEXT:\s*(.*?)\s*USER QUESTION:", prompt, re.DOTALL | re.IGNORECASE)
        query_match = re.search(r"USER QUESTION:\s*(.*)", prompt, re.DOTALL | re.IGNORECASE)

        context_text = context_match.group(1).strip() if context_match else ""
        query_text = query_match.group(1).strip() if query_match else prompt.strip()

        if not context_text or "No indexed documents" in context_text or "No relevant information" in context_text:
            content = "The provided context does not contain information to answer this query."
        else:
            # Extract first sentence or snippet from context for deterministic response
            first_lines = [line for line in context_text.split("\n") if line and not line.startswith("[Source")]
            snippet = first_lines[0] if first_lines else context_text[:150]
            content = f"Based on the provided documents: {snippet}"

        return LLMResponse(
            content=content,
            provider=self.provider_name,
            model=self.model_name,
            token_usage={"prompt_tokens": len(prompt) // 4, "completion_tokens": len(content) // 4},
        )
