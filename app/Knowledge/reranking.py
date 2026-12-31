from sentence_transformers import CrossEncoder

from app.Knowledge.retrieval import RetrievalResult


class KnowledgeReranker:

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        batch_size: int = 16
    ):

        if batch_size <= 0:
            raise ValueError("Batch size must be positive")

        self.model = CrossEncoder(
            model_name,
            device="cpu"
        )

        self.batch_size = batch_size

    def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
        limit: int = 5
    ) -> list[RetrievalResult]:

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if limit <= 0:
            raise ValueError("Limit must be positive")

        if not candidates:
            return []

        pairs = [
            (query, candidate.content)
            for candidate in candidates
        ]

        scores = self.model.predict(
            pairs,
            batch_size=self.batch_size,
            show_progress_bar=False
        )

        ranked = sorted(
            zip(candidates, scores),
            key=lambda item: float(item[1]),
            reverse=True
        )

        return [
            RetrievalResult(
                chunk_id=candidate.chunk_id,
                document_id=candidate.document_id,
                content=candidate.content,
                score=float(score),
                metadata=candidate.metadata
            )
            for candidate, score in ranked[:limit]
        ]