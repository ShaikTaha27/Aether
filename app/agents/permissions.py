from app.agents.agent import Agent


class PermissionManager:

    def has_permission(self, agent: Agent, permission: str) -> bool:
        return permission in agent.permissions

    def grant_permission(self, agent: Agent, permission: str) -> None:
        if permission not in agent.permissions:
            agent.permissions.append(permission)

    def revoke_permission(self, agent: Agent, permission: str) -> None:
        if permission in agent.permissions:
            agent.permissions.remove(permission)

    def check_permission(self, agent: Agent, permission: str) -> bool:
        if not self.has_permission(agent, permission):
            raise PermissionError(
                f"Agent '{agent.id}' does not have permission '{permission}'."
            )

        return True