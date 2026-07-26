"""
Embedding provider abstraction.

Two backends are supported behind one interface:
  - "local": sentence-transformers, runs inside the container, no API key,
    no per-call cost or network dependency. Good default for a portfolio
    deploy where you don't want to require the reader to have an API key.
  - "openai": OpenAI's embeddings API. Higher quality for production use;
    requires OPENAI_API_KEY.

The model is loaded once per process (module-level singleton) since
sentence-transformers model load is expensive (~1-2s) and must not happen
on every request.
"""
from functools import lru_cache

from openai import AsyncOpenAI

from app.core.config import settings


class EmbeddingService:
    def __init__(self) -> None:
        self.provider = settings.EMBEDDING_PROVIDER
        self._local_model = None
        self._openai_client: AsyncOpenAI | None = None
        if self.provider == "openai":
            self._openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    def _get_local_model(self):
        if self._local_model is None:
            # Imported lazily: sentence-transformers + torch are heavy and
            # only needed when EMBEDDING_PROVIDER=local.
            from sentence_transformers import SentenceTransformer

            self._local_model = SentenceTransformer(settings.LOCAL_EMBEDDING_MODEL)
        return self._local_model

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self.provider == "local":
            model = self._get_local_model()
            vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            return [v.tolist() for v in vectors]

        assert self._openai_client is not None
        response = await self._openai_client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL, input=texts
        )
        return [item.embedding for item in response.data]

    async def embed_query(self, query: str) -> list[float]:
        vectors = await self.embed_texts([query])
        return vectors[0]


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()
