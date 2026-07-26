"""
LLM provider abstraction.

Swapping providers is a config change (LLM_PROVIDER=openai|ollama), not a
code change anywhere else in the app -- everything else talks to
`LLMService`, never to a provider SDK directly. Ollama is included so the
whole platform can run with zero external API keys/costs for local
evaluation.
"""
from collections.abc import AsyncIterator
from functools import lru_cache

import httpx
from openai import AsyncOpenAI

from app.core.config import settings


class LLMService:
    def __init__(self) -> None:
        self.provider = settings.LLM_PROVIDER
        self._openai_client: AsyncOpenAI | None = None
        if self.provider == "openai":
            self._openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    async def complete(self, system: str, user: str, temperature: float = 0.2) -> str:
        """Non-streaming completion, used for query rewriting / summarization."""
        if self.provider == "openai":
            assert self._openai_client is not None
            response = await self._openai_client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                temperature=temperature,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
            return response.choices[0].message.content or ""

        # Ollama
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
            )
            resp.raise_for_status()
            return resp.json()["message"]["content"]

    async def stream(self, system: str, user: str, temperature: float = 0.3) -> AsyncIterator[str]:
        """Yields incremental text chunks for SSE streaming to the client."""
        if self.provider == "openai":
            assert self._openai_client is not None
            stream = await self._openai_client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                temperature=temperature,
                stream=True,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
            async for event in stream:
                delta = event.choices[0].delta.content
                if delta:
                    yield delta
            return

        # Ollama streaming (newline-delimited JSON)
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "stream": True,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
            ) as resp:
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    import json

                    chunk = json.loads(line)
                    content = chunk.get("message", {}).get("content", "")
                    if content:
                        yield content


@lru_cache
def get_llm_service() -> LLMService:
    return LLMService()
