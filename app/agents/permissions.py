class PermissionManager:

    def has_permission(
            self,
            agent,
            permission: str
    ) -> bool:

        return permission in agent.permissions

    def grant_permission(
            self,
            agent,
            permission: str
    ):

        if permission not in agent.permission:
            agent.permissions.append(permission)

    def revoke_permission(
            self,
            agent,
            permission: str
    ):

        if permission in agent.permission:
            agent.permissions.remove(permission)

    def check_permission(
            self,
            agent,
            permission: str
    ):

        if not self.has_permission(agent, permission):
            raise PermissionError(
                f"Agent '{agent.id}' does not have permission '{permission}'"
            )

        return True