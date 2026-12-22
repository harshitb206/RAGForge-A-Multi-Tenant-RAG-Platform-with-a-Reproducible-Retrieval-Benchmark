from typing import Optional
import httpx
from fastapi import HTTPException, status
from app.core.config import settings
from app.core.logging import logger
from app.providers.llm.base import LLMProvider, LLMResponse


class GeminiLLMProvider(LLMProvider):
    """Google Gemini REST API integration for RAG generation."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = (api_key if api_key is not None else settings.GEMINI_API_KEY) or ""
        self._model = model or settings.GEMINI_MODEL

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> LLMResponse:
        if not self.api_key or not self.api_key.strip():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env or switch to LLM_PROVIDER=mock.",
            )

        model_name = self._model.replace("models/", "")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={self.api_key.strip()}"

        contents = []
        if system_prompt:
            contents.append({"role": "user", "parts": [{"text": f"SYSTEM INSTRUCTION: {system_prompt}"}]})
        contents.append({"role": "user", "parts": [{"text": prompt}]})

        import asyncio

        payload = {"contents": contents}
        max_retries = 4
        data = None

        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    res = await client.post(url, json=payload)

                if res.status_code == 429 and attempt < max_retries - 1:
                    logger.warning(f"gemini_rate_limited (attempt {attempt + 1}/{max_retries}), retrying in 12s...")
                    await asyncio.sleep(12)
                    continue

                if res.status_code != 200:
                    logger.error("gemini_api_error", status_code=res.status_code)
                    try:
                        err_json = res.json()
                        err_detail = err_json.get("error", {}).get("message", res.text)
                    except Exception:
                        err_detail = f"Status code {res.status_code}"

                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail=f"Gemini API request failed ({res.status_code}): {err_detail}",
                    )

                data = res.json()
                break
            except HTTPException as http_ex:
                if "429" in str(http_ex.detail) and attempt < max_retries - 1:
                    await asyncio.sleep(12)
                    continue
                raise
            except Exception as e:
                logger.error("gemini_generation_exception", error=str(e))
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Gemini generation error: {str(e)}",
                )

        if not data:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Gemini API request failed after retries.",
            )

        candidates = data.get("candidates", [])
        if not candidates or "content" not in candidates[0]:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Gemini API returned an empty response.",
            )

        parts = candidates[0]["content"].get("parts", [])
        text_content = "".join([p.get("text", "") for p in parts])

        usage_metadata = data.get("usageMetadata", {})
        token_usage = {
            "prompt_tokens": usage_metadata.get("promptTokenCount", 0),
            "completion_tokens": usage_metadata.get("candidatesTokenCount", 0),
            "total_tokens": usage_metadata.get("totalTokenCount", 0),
        }

        return LLMResponse(
            content=text_content or "",
            provider=self.provider_name,
            model=self._model,
            token_usage=token_usage,
        )
