from collections import defaultdict
from datetime import datetime, timezone

from app.memory.models import MemoryRecord, MemoryScope
from app.memory.manager import MemoryManagement


class MemoryConsolidator:

    def __init__(self, memory_manager: MemoryManagement):
        self.memory_manager = memory_manager

    def consolidate(
        self,
        agent_id: str | None = None
    ) -> dict:

        memories = self.memory_manager.store.list(
            agent_id=agent_id,
            limit=100000
        )

        groups = defaultdict(list)

        for memory in memories:

            if self._is_expired(memory):
                continue

            key = (
                memory.scope,
                memory.agent_id if memory.scope == MemoryScope.PRIVATE else None,
                memory.memory_type,
                self._normalize(memory.content)
            )

            groups[key].append(memory)


        merged_count = 0
        groups_processed = 0

        for group in groups.values():

            if len(group) < 2:
                continue

            self._merge_group(group)

            merged_count += len(group) - 1
            groups_processed += 1

        expired_count = self.memory_manager.cleanup_expired()
        capacity_removed = self.memory_manager.enforce_capacity()

        return {
            "groups_processed": groups_processed,
            "memories_merged": merged_count,
            "expired_removed": expired_count,
            "capacity_removed": capacity_removed,
            "completed_at": datetime.now(timezone.utc).isoformat()
        }

    def _merge_group(
        self,
        memories: list[MemoryRecord]
    ) -> MemoryRecord:

        primary = max(
            memories,
            key=lambda memory: (
                memory.importance,
                memory.confidence,
                memory.created_at
            )
        )

        total_accesses = sum(
            memory.access_count for memory in memories
        )

        average_confidence = sum(
            memory.confidence for memory in memories
        ) / len(memories)

        all_tags = set()
        source_ids = []

        for memory in memories:

            all_tags.update(memory.tags)
            source_ids.append(memory.id)

            if memory.metadata:
                for key, value in memory.metadata.items():
                    primary.metadata.setdefault(key, value)

        primary.tags = sorted(all_tags)

        primary.importance = max(
            memory.importance for memory in memories
        )

        primary.confidence = average_confidence
        primary.access_count = total_accesses
        primary.last_accessed = max(
            (
                memory.last_accessed
                for memory in memories
                if memory.last_accessed is not None
            ),
            default=None
        )

        primary.metadata["consolidated_from"] = source_ids
        primary.metadata["consolidated_at"] = (
            datetime.now(timezone.utc).isoformat()
        )
        primary.metadata["occurrence_count"] = len(memories)

        self.memory_manager.store.save(primary)

        for memory in memories:

            if memory.id != primary.id:
                self.memory_manager.forget(memory.id)

        return primary

    def _normalize(self, content: str) -> str:

        return " ".join(content.lower().split()).strip()

    def _is_expired(self, memory: MemoryRecord) -> bool:

        if memory.expires_at is None:
            return False

        return memory.expires_at <= datetime.now(timezone.utc)