from datetime import datetime, timezone

from app.memory.models import MemoryRecord, MemoryType
from app.memory.storage import MemoryStore
from app.memory.retrieval import MemoryRetriever
from app.memory.policy import MemoryPolicy
from app.memory.models import MemoryRecord, MemoryType, MemoryScope


class MemoryManagement:

    def __init__(
        self,
        store: MemoryStore,
        retriever: MemoryRetriever,
        max_memories: int = 1000,
        embedding_provider=None,
       
    ):

        self.store = store
        self.retriever = retriever
        self.max_memories = max_memories
        self.policy = MemoryPolicy()
        self.embedding_provider = embedding_provider

    def remember(
        self,
        content: str,
        memory_type: MemoryType,
        agent_id: str | None = None,
        source: str | None = None,
        task_id: str | None = None,
        importance: float = 0.5,
        confidence: float = 1.0,
        tags: list[str] | None = None,
        metadata: dict | None = None,   
        scope: MemoryScope = MemoryScope.PRIVATE,     
    ) -> MemoryRecord:

        accepted, reason = self.policy.evaluate(
            content=content,
            importance=importance,
            confidence=confidence
        )

        if not accepted:
            raise ValueError(f"Memory rejected: {reason}")

        memory = MemoryRecord(
            content=content,
            memory_type=memory_type,
            agent_id=agent_id,
            source=source,
            task_id=task_id,
            importance=importance,
            confidence=confidence,
            scope=scope,
            tags=tags or [],
            metadata=metadata or {}
        )

        self.store.save(memory)

        if self.embedding_provider is not None:
            embedding = self.embedding_provider.embed(memory.content)

            self.store.save_embedding(
                memory_id = memory.id,
                embedding = embedding,
                model = self.embedding_provider.model
            )

        self.enforce_capacity()

        return memory

    def recall(
        self,
        query: str,
        agent_id: str | None = None,
        limit: int = 10
    ) -> list[MemoryRecord]:

        self.cleanup_expired()

        return self.retriever.retrieve(
            query=query,
            agent_id=agent_id,
            limit=limit
        )

    def get(self, memory_id: str) -> MemoryRecord | None:

        memory = self.store.get(memory_id)

        if memory is None:
            return None

        if self._is_expired(memory):
            self.forget(memory_id)
            return None

        self.store.update_access(memory_id)
        memory.access_count += 1

        return memory

    def update(
        self,
        memory_id: str,
        content: str | None = None,
        importance: float | None = None,
        confidence: float | None = None,
        tags: list[str] | None = None,
        metadata: dict | None = None
    ) -> MemoryRecord | None:

        memory = self.store.get(memory_id)

        if memory is None:
            return None

        if self._is_expired(memory):
            self.forget(memory_id)
            return None

        if content is not None:
            memory.content = content

        if importance is not None:
            memory.importance = importance

        if confidence is not None:
            memory.confidence = confidence

        if tags is not None:
            memory.tags = tags

        if metadata is not None:
            memory.metadata = metadata

        self.store.save(memory)

        if content is not None:

            if self.embedding_provider is not None:
                embedding = self.embedding_provider.embed(memory.content)

                self.store.save_embedding(
                    memory_id=memory.id,
                    embedding=embedding,
                    model=self.embedding_provider.model
                )

            else:
                self.store.delete_embedding(memory.id)

        return memory

    def forget(self, memory_id: str) -> bool:

        return self.store.delete(memory_id)

    def cleanup_expired(self) -> int:

        memories = self.store.list(limit=100000)

        expired = [
            memory
            for memory in memories
            if self._is_expired(memory)
        ]

        for memory in expired:
            self.store.delete(memory.id)

        return len(expired)

    def enforce_capacity(self) -> int:

        memories = self.store.list(limit=100000)

        excess = len(memories) - self.max_memories

        if excess <= 0:
            return 0

        candidates = sorted(
            memories,
            key=lambda memory: (
                memory.importance,
                memory.last_accessed or memory.created_at
            )
        )

        removed = 0

        for memory in candidates[:excess]:
            self.store.delete(memory.id)
            removed += 1

        return removed

    def _is_expired(self, memory: MemoryRecord) -> bool:

        if memory.expires_at is None:
            return False

        return memory.expires_at <= datetime.now(timezone.utc)