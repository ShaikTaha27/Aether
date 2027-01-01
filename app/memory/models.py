from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid


class MemoryType(str, Enum):
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"


class MemoryScope(str, Enum):
    PRIVATE = "private"
    SHARED = "shared"


@dataclass
class MemoryRecord:
    content: str
    memory_type: MemoryType

    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    agent_id: str | None = None
    source: str | None = None
    task_id: str | None = None

    scope: MemoryScope = MemoryScope.PRIVATE

    importance: float = 0.5
    confidence: float = 1.0

    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    last_accessed: datetime | None = None
    access_count: int = 0
    expires_at: datetime | None = None