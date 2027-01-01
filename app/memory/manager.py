from datetime import datetime, timezone

from app.memory.models import MemoryRecord, MemoryType, MemoryScope
from app.memory.storage import MemoryStore
from app.memory.retrieval import MemoryRetriever
from app.memory.policy import MemoryPolicy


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
        self._save_embedding(memory)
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
        memory.last_accessed = datetime.now(timezone.utc)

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

        new_content = content if content is not None else memory.content
        new_importance = (
            importance if importance is not None else memory.importance
        )
        new_confidence = (
            confidence if confidence is not None else memory.confidence
        )

        accepted, reason = self.policy.evaluate(
            content=new_content,
            importance=new_importance,
            confidence=new_confidence
        )

        if not accepted:
            raise ValueError(f"Memory rejected: {reason}")

        content_changed = new_content != memory.content

        memory.content = new_content
        memory.importance = new_importance
        memory.confidence = new_confidence

        if tags is not None:
            memory.tags = tags

        if metadata is not None:
            memory.metadata = metadata

        self.store.save(memory)

        if content_changed and self.embedding_provider is not None:
            self._save_embedding(memory)

        return memory

    def forget(self, memory_id: str) -> bool:

        return self.store.delete(memory_id)

    def cleanup_expired(self) -> int:

        now = datetime.now(timezone.utc)
        memories = self.store.list(limit=self.max_memories + 1000)

        deleted = 0

        for memory in memories:
            if self._is_expired(memory, now):
                if self.store.delete(memory.id):
                    deleted += 1

        return deleted

    def enforce_capacity(self) -> int:

        memories = self.store.list(limit=self.max_memories + 1000)

        excess = len(memories) - self.max_memories

        if excess <= 0:
            return 0

        # Remove lowest-value memories first.
        memories.sort(
            key=lambda memory: (
                memory.importance,
                memory.confidence,
                memory.created_at
            )
        )

        deleted = 0

        for memory in memories[:excess]:
            if self.store.delete(memory.id):
                deleted += 1

        return deleted

    @staticmethod
    def _is_expired(
        memory: MemoryRecord,
        now: datetime | None = None
    ) -> bool:

        if memory.expires_at is None:
            return False

        now = now or datetime.now(timezone.utc)
        expiry = memory.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        return expiry <= now

    def _save_embedding(self, memory: MemoryRecord) -> None:

        if self.embedding_provider is None:
            return

        embedding = self.embedding_provider.embed(memory.content)

        self.store.save_embedding(
            memory_id=memory.id,
            embedding=embedding,
            model=self.embedding_provider.model
        )