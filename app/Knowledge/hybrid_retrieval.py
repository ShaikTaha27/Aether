from app.Knowledge.storage import KnowledgeStore
from app.Knowledge.vector_store import KnowledgeVectorStore
from app.Knowledge.embedding_service import KnowledgeEmbeddingService
from app.Knowledge.retrieval import RetrievalResult


class HybridRetriever:

    def __init__(
        self,
        store: KnowledgeStore,
        vector_store: KnowledgeVectorStore,
        embedding_service: KnowledgeEmbeddingService,
        rrf_k: int = 60
    ):
        if rrf_k <= 0:
            raise ValueError("RRF constant must be positive")

        self.store = store
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.rrf_k = rrf_k

    def retrieve(
        self,
        query: str,
        limit: int = 5,
        candidate_limit: int = 20
    ) -> list[RetrievalResult]:

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if limit <= 0 or candidate_limit <= 0:
            raise ValueError("Retrieval limits must be positive")

        # KEYWORD RETRIEVAL

        keyword_results = self.store.search_chunks(
            query=query,
            limit=candidate_limit
        )

        # SEMANTIC RETRIEVAL

        provider = self.embedding_service.provider

        if getattr(provider, "client", None) is None:
            return [
                RetrievalResult(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    score=1.0 / rank,
                    metadata=chunk.metadata
                )
                for rank, chunk in enumerate(
                    keyword_results[:limit],
                    start=1
                )
            ]

        query_vector = provider.embed(query)

        semantic_results = self.vector_store.search(
            query_vector=query_vector,
            limit=candidate_limit
        )

        # RECIPROCAL RANK FUSION

        scores: dict[str, float] = {}
        chunks: dict[str, RetrievalResult] = {}

        for rank, point in enumerate(semantic_results, start=1):

            payload = point.payload or {}

            chunk_id = payload.get("chunk_id")
            document_id = payload.get("document_id")
            content = payload.get("content")

            if not chunk_id or not document_id or content is None:
                continue

            scores[chunk_id] = (
                scores.get(chunk_id, 0.0)
                + 1.0 / (self.rrf_k + rank)
            )

            chunks[chunk_id] = RetrievalResult(
                chunk_id=chunk_id,
                document_id=document_id,
                content=content,
                score=0.0,
                metadata=payload.get("metadata", {})
            )

        for rank, chunk in enumerate(keyword_results, start=1):

            scores[chunk.id] = (
                scores.get(chunk.id, 0.0)
                + 1.0 / (self.rrf_k + rank)
            )

            if chunk.id not in chunks:
                chunks[chunk.id] = RetrievalResult(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    score=0.0,
                    metadata=chunk.metadata
                )

        ranked_results = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        return [ 
            RetrievalResult(
                chunk_id=chunks[chunk_id].chunk_id,
                document_id=chunks[chunk_id].document_id,
                content=chunks[chunk_id].content,
                score=fusion_score,
                metadata=chunks[chunk_id].metadata
            )
            for chunk_id, fusion_score in ranked_results[:limit]
        ]