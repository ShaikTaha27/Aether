from dataclasses import dataclass, field
from datetime import datetime, timezone
import uuid
from typing import Any


@dataclass
class GraphEntity:

    name: str
    entity_type: str

    id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    description: str = ""

    aliases: list[str] = field(default_factory=list)

    properties: dict[str, Any] = field(
        default_factory=dict
    )

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


@dataclass
class GraphRelation:

    source_entity_id: str
    target_entity_id: str
    relation_type: str

    id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    description: str = ""

    properties: dict[str, Any] = field(
        default_factory=dict
    )

    source_document_id: str | None = None

    source_chunk_id: str | None = None

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )