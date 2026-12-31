from app.agents.agent import Agent


class AgentRegistry:

    def __init__(self):
        self.agents: dict[str, Agent] = {}

    def register(self, agent: Agent):

        if agent.id in self.agents:
            raise ValueError(f"Agent already registered: {agent.id}")

        self.agents[agent.id] = agent

    def get(self, agent_id: str) -> Agent | None:
        return self.agents.get(agent_id)

    def list_agents(self) -> list[Agent]:
        return list(self.agents.values())

    def find_by_skill(self, skill: str) -> list[Agent]:

        return [
            agent
            for agent in self.agents.values()
            if skill.lower() in [s.lower() for s in agent.skills]
        ]

    def find_by_tool(self, tool_name: str) -> list[Agent]:

        return [
            agent
            for agent in self.agents.values()
            if tool_name in agent.tools
        ]