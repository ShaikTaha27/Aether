
import re
import math

from app.memory.vector_search import VectorSearch
from app.memory.models import MemoryRecord
from app.memory.storage import MemoryStore
from datetime import datetime, timezone



class MemoryRetriever:

    def __init__(
            self, 
            store: MemoryStore,
            embedding_provider=None
         ):
            self.store = store
            self.embedding_provider = embedding_provider
            self.vector_search = VectorSearch()

    def retrieve(
        self,
        query: str,
        agent_id: str | None = None,
        limit: int = 10
    ) -> list[MemoryRecord]:

        memories = self.store.list(
            agent_id=agent_id,
            include_shared=True,
            limit=1000
        )

        semantic_scores = {}

        if self.embedding_provider is not None:

            query_embedding = self.embedding_provider.embed(query)

            stored_embeddings = self.store.list_embeddings(
                limit=1000
            )

            compatible_embeddings = [
                (item["memory_id"], item["embedding"])
                for item in stored_embeddings
                if item["model"] == self.embedding_provider.model
            ]

            semantic_scores = dict(
                self.vector_search.rank(
                    query_embedding=query.embedding,
                    memory_embedding=compatible_embeddings,
                    limit=1000
                )
            )
                 
        query_terms = self._tokenize(query)

        ranked = []

        for memory in memories:

            memory_terms = self._tokenize(
                memory.content + " " + " ".join(memory.tags)
            )

            relevance = self._calculate_relevance(
                query_terms,
                memory_terms
            )

            importance = memory.importance
            confidence = memory.confidence
            freshness = self._calculate_freshness(memory)

            semantic = semantic_scores.get(memory.id, 0.0)

            score = (
                semantic * 0.40
                + relevance * 0.20
                + importance * 0.15
                + confidence * 0.10
                + freshness * 0.15
            )

            if relevance > 0 or semantic > 0:
                ranked.append((score, memory))

        ranked.sort(
            key=lambda item: item[0],
            reverse=True
        )

        results = []

        for _, memory in ranked[:limit]:

            self.store.update_access(memory.id)
            memory.access_count += 1

            results.append(memory)

        return results

    def _calculate_relevance(
        self,
        query_terms: set[str],
        memory_terms: set[str]
    ) -> float:

        if not query_terms or not memory_terms:
            return 0.0

        intersection = query_terms & memory_terms

        return len(intersection) / math.sqrt(
            len(query_terms) * len(memory_terms)
        )

    def _tokenize(self, text: str) -> set[str]:

        return {
            word
            for word in re.findall(
                r"\b[a-zA-Z0-9_]+\b",
                text.lower()
            )
            if len(word) > 1
        }

    def _calculate_freshness(self, memory):

        now = datetime.now(timezone.utc)
        created_at = memory.created_at

        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        age = now - created_at
        age_days = max(age.total_seconds() / 86400, 0)

        half_life = 30

        return math.exp(
            -math.log(2) * age_days / half_life
        )
