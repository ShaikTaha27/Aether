
import json

from app.agents.registry import AgentRegistry
from app.agents.workforce import AgentWorkforce
from app.llm.openai_provider import OpenAIProvider


class AgentCoordinator:

    def __init__(
        self,
        agent_registry: AgentRegistry,
        workforce: AgentWorkforce
    ):
        self.agent_registry = agent_registry
        self.workforce = workforce
        self.llm = OpenAIProvider()

    async def delegate(self, objective: str):

        available_agents = [
            {
                "id": agent.id,
                "name": agent.name,
                "role": agent.role,
                "objective": agent.objective,
                "skills": agent.skills
            }
            for agent in self.agent_registry.list_agents()
        ]

        response = await self.llm.generate(
            [
                {
                    "role": "system",
                    "content": (
                        "You are AETHER's Coordinator. "
                        "Analyse the objective and select the most "
                        "suitable specialists. "
                        "Delegate only tasks that contribute to "
                        "the original objective. "
                        "Return JSON with a list called assignments. "
                        "Each assignment must contain agent_id and task."
                    )
                },
                {
                    "role": "user",
                    "content": json.dumps({
                        "objective": objective,
                        "available_agents": available_agents
                    })
                }
            ],
            response_format={"type": "json_object"}
        )

        decision = json.loads(
            response.choices[0].message.content
        )

        assignments = []

        for assignment in decision["assignments"]:

            agent_id = assignment["agent_id"]
            task = assignment["task"]

            agent = self.agent_registry.get(agent_id)

            if agent is None:
                continue

            result = await self.workforce.assign(
                agent_id=agent_id,
                objective=task
            )

            assignments.append({
                "agent_id": agent_id,
                "task": task,
                "result": result
            })

        report = await self.synthesize(objective, assignments)

        return {
            "objective": objective,
            "assignments": assignments,
            "report": report
        }

    async def synthesize(self, objective: str, assignments: list[dict]):

        specialist_results = [
            {
                "agent_id": item["agent_id"],
                "task": item["task"],
                "status": item["result"]["status"],
                "findings": item["result"]["findings"],
                "final_response": item["result"]["final_response"],
                "errors": item["result"]["error"]
            }
            for item in assignments
        ]

        response = await self.llm.generate(
            [
                {
                    "role": "system",
                    "content": """
                    You are AETHER's Intelligence Synthesizer.

                    Analyse findings produced by multiple specialist agents.

                    Your responsibilities:
                    - Combine relevant findings.
                    - Identify agreements and contradictions.
                    - Distinguish verified evidence from assumptions.
                    - Identify missing information.
                    - Never invent facts or evidence.
                    - Produce a structured intelligence report.
                    """
                },
                {
                    "role": "user",
                    "content": json.dumps({
                        "objective": objective,
                        "specialist_results": specialist_results
                    }, default=str)
                }
            ]
        )

        return response.choices[0].message.content