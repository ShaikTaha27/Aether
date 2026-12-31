import uuid
from typing import Any

from app.memory.models import MemoryRecord, MemoryType
from app.memory.working import WorkingMemory
from app.memory.storage import MemoryStore
from app.memory.retrieval import MemoryRetriever
from app.memory.manager import MemoryManagement
from app.memory.consolidation import MemoryConsolidator
from app.memory.models import MemoryRecord, MemoryType, MemoryScope

class MemoryEngine:

    def __init__(
        self,
        agent_id: str,
        database_path: str = "data/atlas_memory.db",
        embedding_provider = None
    ):

        self.agent_id = agent_id
        self.session_id = str(uuid.uuid4())

        self.working_memory = WorkingMemory(
            agent_id=agent_id,
            session_id=self.session_id
        )

        self.store = MemoryStore(database_path)

        self.retriever = MemoryRetriever(
            store=self.store,
            embedding_provider=embedding_provider
            )

        self.manager = MemoryManagement(
            store=self.store,
            retriever=self.retriever,
            embedding_provider=embedding_provider
        )

        self.consolidator = MemoryConsolidator(
            self.manager
        )

    def add_working_memory(
        self,
        content: str,
        source: str | None = None,
        task_id: str | None = None,
        importance: float = 0.5,
        metadata: dict[str, Any] | None = None
    ) -> MemoryRecord:

        return self.working_memory.add(
            content=content,
            source=source,
            task_id=task_id,
            importance=importance,
            metadata=metadata
        )

    def remember(
        self,
        content: str,
        memory_type: MemoryType,
        importance: float = 0.5,
        confidence: float = 1.0,
        source: str | None = None,
        task_id: str | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        scope: MemoryScope = MemoryScope.PRIVATE
    ) -> MemoryRecord:

        return self.manager.remember(
            content=content,
            memory_type=memory_type,
            agent_id=self.agent_id,
            source=source,
            task_id=task_id,
            importance=importance,
            confidence=confidence,
            tags=tags,
            metadata=metadata,
            scope=scope
        )

    def recall(
        self,
        query: str,
        limit: int = 10
    ) -> list[MemoryRecord]:

        return self.manager.recall(
            query=query,
            agent_id=self.agent_id,
            limit=limit
        )

    def forget(self, memory_id: str) -> bool:

        return self.manager.forget(memory_id)

    def consolidate(self) -> dict:

        return self.consolidator.consolidate(
            agent_id=self.agent_id
        )

    def build_context(
        self,
        query: str,
        limit: int = 10
    ) -> str:

        working_context = self.working_memory.build_context()

        recalled_memories = self.recall(
            query=query,
            limit=limit
        )

        long_term_context = "\n\n".join(
            f"[{memory.memory_type.value}] {memory.content}"
            for memory in recalled_memories
        )

        return "\n\n".join(
            section
            for section in [working_context, long_term_context]
            if section
        )

    def close(self) -> None:

        self.store.close()