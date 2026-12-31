from app.agents.registry import AgentRegistry
from app.agents.runtime import AgentRuntime
from app.tools.registry import ToolRegistry


class AgentWorkforce:

    def __init__(
        self,
        agent_registry: AgentRegistry,
        tool_registry: ToolRegistry
    ):
        self.agent_registry = agent_registry
        self.tool_registry = tool_registry

    async def assign(self, agent_id: str, objective: str):

        agent = self.agent_registry.get(agent_id)

        if agent is None:
            raise ValueError(f"Agent '{agent_id}' not found.")

        runtime = AgentRuntime(
            agent=agent,
            tool_registry=self.tool_registry
        )

        state = await runtime.execute(objective)

        return {
            "agent_id": agent.id,
            "agent_name": agent.name,
            "objective": objective,
            "status": state.status,
            "findings": state.findings,
            "completed_tasks": state.completed_tasks,
            "tool_history": state.tool_history,
            "final_response": state.final_response,
            "error": state.error
        }