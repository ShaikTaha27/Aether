from app.Knowledge.models import KnowledgeChunk
from app.memory.embeddings import EmbeddingsProvider


class KnowledgeEmbeddingService:

    def __init__(
        self,
        provider: EmbeddingsProvider
    ):
        self.provider = provider

    def embed_chunks(
        self,
        chunks: list[KnowledgeChunk]
    ) -> list[tuple[KnowledgeChunk, list[float]]]:

        if not chunks:
            return []

        texts = [
            chunk.content
            for chunk in chunks
        ]

        vectors = self.provider.embed_many(texts)

        if len(vectors) != len(chunks):
            raise ValueError(
                "Embedding count does not match chunks count"
            )

        return list(zip(chunks, vectors))