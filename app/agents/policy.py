from dataclasses import dataclass

from app.agents.permissions import PermissionManager
from app.agents.agent import Agent

@dataclass
class PolicyDecision:
    allowed: bool
    requires_approval: bool = False
    reason: str = ""

class PolicyEngine:

    def __init__(self):
        self.permission_manager = PermissionManager()

    def evaluate(
            self,
            agent: Agent,
            tool_name: str
    ) -> PolicyDecision:

        if tool_name in agent.tools:
            return PolicyDecision(
                allowed=False,
                reason="Tool is not authorized for this agent."
            )

        try:
            self.permission_manager.check_permission(
                agent,
                "tool.execute"

            )

        except PermissionError as error:
            return PolicyDecision(
                allowed=False,
                reason=str(error)
            )

        if tool_name in agent.approval_required_tools:
            return PolicyDecision(
                allowed=True,
                requires_approval=True,
                reason="Human approval required."
            )

        return PolicyDecision(
            allowed=True,
            reason="Action permitted."
        )
