from app.Knowledge.query_expansion import QueryExpander
from app.Knowledge.hybrid_retrieval import HybridRetriever
from app.Knowledge.reranking import KnowledgeReranker
from app.Knowledge.retrieval import RetrievalResult


class KnowledgeRetrievalPipeline:

    def __init__(
        self,
        query_expander: QueryExpander,
        hybrid_retriever: HybridRetriever,
        reranker: KnowledgeReranker
    ):
        self.query_expander = query_expander
        self.hybrid_retriever = hybrid_retriever
        self.reranker = reranker

    async def retrieve(
        self,
        query: str,
        limit: int = 5,
        candidate_limit: int = 20
    ) -> list[RetrievalResult]:

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if limit <= 0 or candidate_limit <= 0:
            raise ValueError("Retrieval limits must be positive")

        # 1. QUERY EXPANSION

        expanded_queries = await self.query_expander.expand(query)

        # 2. HYBRID RETRIEVAL FOR EACH QUERY

        candidates: dict[str, RetrievalResult] = {}

        for expanded_query in expanded_queries:

            results = self.hybrid_retriever.retrieve(
                query=expanded_query,
                limit=candidate_limit,
                candidate_limit=candidate_limit
            )

            # 3. DEDUPLICATE CANDIDATES

            for result in results:

                existing = candidates.get(result.chunk_id)

                if existing is None or result.score > existing.score:
                    candidates[result.chunk_id] = result

        if not candidates:
            return []

        # 4. RERANK USING THE ORIGINAL QUERY

        reranked_results = self.reranker.rerank(
            query=query,
            candidates=list(candidates.values()),
            limit=limit
        )

        return reranked_results