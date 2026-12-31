from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class AgentMessage:

    sender_id: str
    recipient_id: str
    content: Any
    message_type: str = "information"
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class AgentCommunication:

    def __init__(self):
        self.inboxes: dict[str, list[AgentMessage]] = {}

    def send(self, message: AgentMessage):

        self.inboxes.setdefault(
            message.recipient_id, []
        ).append(message)

    def receive(self, agent_id: str) -> list[AgentMessage]:

        return self.inboxes.pop(agent_id, [])

    def broadcast(
        self,
        sender_id: str,
        recipients: list[str],
        content: Any
    ):

        for recipient_id in recipients:

            if recipient_id == sender_id:
                continue

            self.send(
                AgentMessage(
                    sender_id=sender_id,
                    recipient_id=recipient_id,
                    content=content
                )
            )