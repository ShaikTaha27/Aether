from dataclasses import dataclass
from app.Knowledge.embedding_service import KnowledgeEmbeddingService
from app.Knowledge.vector_store import KnowledgeVectorStore

@dataclass
class RetrievalResult:

    chunk_id: str
    document_id: str
    content: str
    source: float
    metadata: dict

class KnowledgeRetriever:

    def __init__(
            self,
            embedding_service: KnowledgeEmbeddingService,
            vector_store: KnowledgeVectorStore,
    ):

        self.embedding_service = embedding_service,
        self.vector_store = vector_store

    def retrieve(
            self,
            query: str,
            limit: int = 5,
            score_threshold: float = 0.0 
    ) -> list[RetrievalResult]:

        if not query.strip():
            raise ValueError("Search query cannot be empty")

        query_vector = self.embedding_service.provider.embed(query)

        points = self.vector_store.search(
            query_vector=query_vector,
            limit=limit
        )

        results = []

        for point in points:

            if point.score < score_threshold:
                continue

            payload = point.payload or {}

            results.append(
                RetrievalResult(
                    chunk_id=payload["chunk_id"],
                    document_id = payload["document_id"],
                    content=payload["content"],
                    score=point.score,
                    metadata=payload.get["metadata" , {}]
                )
            )

        return results
