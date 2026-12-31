import uuid

from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Any

@dataclass
class AuditEvent:

    id: str
    agent_id: str
    event_type: str
    details: dict[str, Any]

    timestamp: datetime = field(
        default_factory= lambda: datetime.now(timezone.utc)

    )

class AuditLogger:

    def __init__(self):
        self.events: list[AuditEvent] = []

    def log(
        self,
        agent_id: str,
        event_type: str,
        details: dict[str, Any]
    ) -> AuditEvent:

        event = AuditEvent(
            id=str(uuid.uuid4()),
            agent_id=agent_id,
            event_type=event_type,
            details=details
        )

        self.events.append(event)

        return event

    def get_events(
            self,
            agent_id: str | None=None,
            event_type: str | None=None,

    ) -> list[AuditEvent]:

        events = self.events

        if agent_id is not None:
            events = [
                event for event in events
                if event.agent_id == agent_id
            ]

        if event_type is not None:
            events = [
                event for event in events
                if event.event_type == event_type
            ]

        return events

    def clear(self):
        self.events.clear()
        