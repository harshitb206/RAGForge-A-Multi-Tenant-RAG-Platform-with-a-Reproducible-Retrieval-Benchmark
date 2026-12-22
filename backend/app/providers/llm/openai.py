from typing import Optional
import httpx
from fastapi import HTTPException, status
from app.core.config import settings
from app.core.logging import logger
from app.providers.llm.base import LLMProvider, LLMResponse


class OpenAILLMProvider(LLMProvider):
    """OpenAI API integration for RAG generation."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = (api_key if api_key is not None else settings.OPENAI_API_KEY) or ""
        self._model = model or settings.OPENAI_MODEL

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> LLMResponse:
        if not self.api_key or not self.api_key.strip():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OpenAI API key is not configured. Set OPENAI_API_KEY in backend/.env or switch to LLM_PROVIDER=mock.",
            )

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._model,
            "messages": messages,
            "temperature": 0.2,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                res = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )

            if res.status_code != 200:
                logger.error("openai_api_error", status_code=res.status_code)
                try:
                    err_json = res.json()
                    err_detail = err_json.get("error", {}).get("message", res.text)
                except Exception:
                    err_detail = f"Status code {res.status_code}"

                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"OpenAI API error ({res.status_code}): {err_detail}",
                )

            data = res.json()
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            token_usage = {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            }

            return LLMResponse(
                content=content or "",
                provider=self.provider_name,
                model=self._model,
                token_usage=token_usage,
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error("openai_generation_exception", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"OpenAI generation error: {str(e)}",
            )
