from datetime import datetime, timezone
from typing import Any

class SharedContext:

    def __init__(self):
        self.contexts: dict[str, list[dict[str, Any]]] ={}

    def add_finding(
            self,
            collaboration_id: str,
            agent_id: str,
            content: Any,
            category: str = "general"
    ):
        self.contexts.setdefault(
            collaboration_id, []
        ).append({
            "agent_id": agent_id,
            "content": content,
            "category": category,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    def get_findings(
            self,
            collaboration_id: str,
            category: str | None = None
    ) -> list[dict[str, Any]]:

        findings = self.contexts.get(collaboration_id, [])

        if category is None:
            return findings.copy()

        return [
            finding
            for finding in findings
            if finding["category"] == category
        ]

    def clear(self, collaboration_id: str):
        self.contexts.pop(collaboration_id, None)