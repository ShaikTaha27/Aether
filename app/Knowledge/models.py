from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

class DocumentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Document:

    name: str
    source: str
    content_type: str

    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    status: DocumentStatus = DocumentStatus.PENDING

    metadata: dict[str, Any] = field(default_factory=dict)

    content_hash: str | None = None

    created_at: datetime = field(
        default_factory = lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    error: str | None = None

@dataclass
class KnowledgeChunk:

    document_id: str
    content: str
    chunk_index: int

    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    metadata: dict[str, Any]= field(default_factory=dict)

    created_at: datetime = field(
        default_factory = lambda: datetime.now(timezone.utc)
    )