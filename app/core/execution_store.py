from datetime import datetime, timezone
from typing import Any


class ExecutionStore:

    def __init__(self):
        self.executions: dict[str, dict[str, Any]] = {}

    def create(self, execution_id: str, data: dict):
        record = {
            **data,
            "id": execution_id,
            "status": data.get("status", "pending"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

        self.executions[execution_id] = record
        return record

    def update(self, execution_id: str, data: dict):
        if execution_id not in self.executions:
            raise ValueError("Execution not found")

        self.executions[execution_id].update(data)
        self.executions[execution_id]["updated_at"] = (
            datetime.now(timezone.utc).isoformat()
        )

        return self.executions[execution_id]

    def get(self, execution_id: str):
        return self.executions.get(execution_id)

    def list(self, limit: int = 100):
        records = list(self.executions.values())
        records.reverse()
        return records[:limit]

    def delete(self, execution_id: str):
        return self.executions.pop(execution_id, None) is not None