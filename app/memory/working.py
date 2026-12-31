
from datetime import datetime, timezone
from typing import Any

from app.memory.models import MemoryRecord, MemoryType


class WorkingMemory:

    def __init__(
        self,
        agent_id: str,
        session_id: str,
        max_records: int = 100
    ):
        self.agent_id = agent_id
        self.session_id = session_id
        self.max_records = max_records

        self.records: dict[str, MemoryRecord] = {}

    def add(
        self,
        content: str,
        source: str | None = None,
        task_id: str | None = None,
        importance: float = 0.5,
        metadata: dict[str, Any] | None = None
    ) -> MemoryRecord:

        record = MemoryRecord(
            content=content,
            memory_type=MemoryType.WORKING,
            agent_id=self.agent_id,
            source=source,
            task_id=task_id,
            importance=importance,
            metadata=metadata or {}
        )

        self.records[record.id] = record

        self._enforce_capacity()

        return record

    def get(self, memory_id: str) -> MemoryRecord | None:

        record = self.records.get(memory_id)

        if record:
            record.last_accessed = datetime.now(timezone.utc)
            record.access_count += 1

        return record

    def update(
        self,
        memory_id: str,
        content: str
    ) -> MemoryRecord | None:

        record = self.records.get(memory_id)

        if not record:
            return None

        record.content = content
        record.last_accessed = datetime.now(timezone.utc)

        return record

    def remove(self, memory_id: str) -> bool:

        return self.records.pop(memory_id, None) is not None

    def get_all(self) -> list[MemoryRecord]:

        return list(self.records.values())

    def build_context(self) -> str:

        return "\n\n".join(
            f"[{record.source or 'memory'}] {record.content}"
            for record in self.records.values()
        )

    def clear(self) -> None:

        self.records.clear()

    def _enforce_capacity(self) -> None:

        while len(self.records) > self.max_records:

            lowest_priority = min(
                self.records.values(),
                key=lambda record: (
                    record.importance,
                    record.last_accessed or record.created_at
                )
            )

            self.remove(lowest_priority.id)
