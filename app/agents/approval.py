import asyncio
import uuid

from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Any

@dataclass
class ApprovalRequest:

    id: str
    agent_id: str
    tool_name: str
    arguments: dict[str, Any]

    status: str = "pending"
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

class ApprovalManager:
    def __init__(self):
        self.pending: dict[str, ApprovalRequest] = {}
        self.resolutions: dict[str, asyncio.Future] = {}

    async def request_approval(
            self,
            agent_id: str,
            tool_name: str,
            arguments: dict[str, Any],
            timeout: int = 300
    ) -> bool:

        request_id = str(uuid.uuid4())

        request = ApprovalRequest(
            id=request_id,
            agent_id=agent_id,
            tool_name=tool_name,
            arguments=arguments
        )

        future = asyncio.get_running_loop().create_future()

        self.pending[request_id] = request
        self.resolutions[request_id] = future

        try:
            approved = await asyncio.wait_for(
                future,
                timeout=timeout
            )

            return approved

        except asyncio.TimeoutError:
            request.status = "expired"
            return False

        finally:
            self.pending.pop(request_id, None)
            self.resolutions.pop(request_id, None)

    def approve(self, request_id: str) -> bool:

        request = self.pending.get(request_id)
        future = self.resolutions.get(request_id)

        if request is None or future is None or future.done():
            return False

        request.status = "approved"
        future.set_result(True)

        return True

    def reject(self, request_id: str) -> bool:

        request = self.pending.get(request_id)
        future = self.resolutions.get(request_id)

        if request is None or future is None or future.done():
            return False

        request.status = "rejected"
        future.set_result(False)

        return True

    def get_pending_requests(self) -> list[ApprovalRequest]:
        return list(self.pending.values())