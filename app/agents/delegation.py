import json

from app.llm.openai_provider import OpenAIProvider
from app.agents.agent import Agent


class TaskDelegator:

    def __init__(self):
        self.llm = OpenAIProvider()

    async def create_assignments(
        self,
        objective: str,
        available_agents: list[Agent]
    ) -> list[dict]:

        if not available_agents:
            raise ValueError("No agents available for delegation")

        agent_inventory = [
            {
                "id": agent.id,
                "name": agent.name,
                "role": agent.role,
                "skills": agent.skills
            }
            for agent in available_agents
        ]

        messages = [
            {
                "role": "system",
                "content": """
You are an intelligent multi-agent task delegation engine.

Your responsibility is to decompose a complex objective into
specialized tasks and assign each task to the most suitable agent.

Rules:
1. Break the objective into clear, actionable tasks.
2. Assign each task to an available agent based on their skills.
3. Only use agent IDs provided in the inventory.
4. The required_skill must exactly match one of the assigned
   agent's listed skills.
5. Each agent may receive only one task.
6. Tasks should collectively address the original objective.
7. Make tasks specific and independently executable.

Return valid JSON in this format:

{
    "assignments": [
        {
            "agent_id": "agent_id",
            "required_skill": "skill_name",
            "objective": "Specific task objective"
        }
    ]
}
"""
            },
            {
                "role": "user",
                "content": json.dumps({
                    "objective": objective,
                    "available_agents": agent_inventory
                })
            }
        ]

        response = await self.llm.generate(
            messages=messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Task delegation returned an empty response")

        result = json.loads(content)

        assignments = result.get("assignments")

        if not isinstance(assignments, list) or not assignments:
            raise ValueError("No valid task assignments generated")

        agent_lookup = {
            agent.id: agent
            for agent in available_agents
        }

        validated_assignments = []
        assigned_agents = set()

        for assignment in assignments:

            agent_id = assignment.get("agent_id")
            required_skill = assignment.get("required_skill")
            task_objective = assignment.get("objective")

            if agent_id not in agent_lookup:
                raise ValueError(f"Unknown agent: {agent_id}")

            if agent_id in assigned_agents:
                raise ValueError(f"Agent assigned multiple tasks: {agent_id}")

            if not isinstance(task_objective, str) or not task_objective.strip():
                raise ValueError("Invalid task objective")

            agent = agent_lookup[agent_id]

            if not isinstance(required_skill, str):
                raise ValueError("Invalid required skill")

            if required_skill.lower() not in [
                skill.lower() for skill in agent.skills
            ]:
                raise ValueError(
                    f"Agent {agent_id} does not possess skill: {required_skill}"
                )

            assigned_agents.add(agent_id)

            validated_assignments.append({
                "agent_id": agent_id,
                "required_skill": required_skill,
                "objective": task_objective.strip()
            })

        return validated_assignments