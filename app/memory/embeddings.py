from openai import OpenAI

from app.core.config import settings


class EmbeddingsProvider:

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError

    def embed_many(
        self,
        texts: list[str]
    ) -> list[list[float]]:
        raise NotImplementedError


class OpenAIEmbeddingProvider(EmbeddingsProvider):

    def __init__(
        self,
        model: str = "text-embedding-3-small"
    ):
        self.client = None
        self.model = model

        if settings.OPENAI_API_KEY:
            self.client = OpenAI(
                api_key=settings.OPENAI_API_KEY
            )

    def embed(self, text: str) -> list[float]:

        if not text.strip():
            raise ValueError("Cannot embed empty text.")

        if self.client is None:
            raise RuntimeError(
                "OPENAI_API_KEY is not configured. "
                "Cannot generate embeddings."
            )

        response = self.client.embeddings.create(
            model=self.model,
            input=text
        )

        return response.data[0].embedding

    def embed_many(
        self,
        texts: list[str]
    ) -> list[list[float]]:

        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Cannot embed empty text.")

        if self.client is None:
            raise RuntimeError(
                "OPENAI_API_KEY is not configured. "
                "Cannot generate embeddings."
            )

        response = self.client.embeddings.create(
            model=self.model,
            input=texts
        )

        return [
            item.embedding
            for item in sorted(
                response.data,
                key=lambda item: item.index
            )
        ]