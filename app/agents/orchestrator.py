import asyncio

from app.agents.registry import AgentRegistry
from app.agents.runtime import AgentRuntime
from app.agents.approval import ApprovalManager
from app.tools.registry import ToolRegistry
from app.infrastructure.manager import InfrastructureManager
from app.agents.communication import AgentCommunication, AgentMessage
from app.agents.shared_context import SharedContext
from app.agents.conflict import ConflictResolver
from app.agents.aggregator import ResultAggregator
from app.agents.delegation import TaskDelegator


class MultiAgentOrchestrator:

    def __init__(
        self,
        agent_registry: AgentRegistry,
        tool_registry: ToolRegistry,
        infrastructure: InfrastructureManager,
        approval_manager: ApprovalManager
    ):
        self.agent_registry = agent_registry
        self.tool_registry = tool_registry
        self.infrastructure = infrastructure
        self.approval_manager = approval_manager

        self.runtimes: dict[str, AgentRuntime] = {}

        self.communication = AgentCommunication()
        self.shared_context = SharedContext()
        self.conflict_resolver = ConflictResolver(self.infrastructure)
        self.aggregator = ResultAggregator(self.infrastructure)
        self.delegator = TaskDelegator(self.infrastructure)

    # RUNTIME MANAGEMENT

    def get_runtime(self, agent_id: str) -> AgentRuntime:

        if agent_id in self.runtimes:
            return self.runtimes[agent_id]

        agent = self.agent_registry.get(agent_id)

        if agent is None:
            raise ValueError(f"Agent not found: {agent_id}")

        runtime = AgentRuntime(
            agent=agent,
            tool_registry=self.tool_registry,
            infrastructure=self.infrastructure,
            approval_manager=self.approval_manager
        )

        self.runtimes[agent_id] = runtime

        return runtime

    # INDIVIDUAL AGENT EXECUTION

    async def execute_agent(self, agent_id: str, objective: str):

        runtime = self.get_runtime(agent_id)
        result = await runtime.execute(objective)

        return {
            "agent_id": agent_id,
            "agent_name": runtime.agent.name,
            "status": result.status,
            "objective": objective,
            "response": result.final_response,
            "findings": result.findings,
            "error": result.error
        }

    # PARALLEL EXECUTION

    async def execute_parallel(self, assignments: list[dict]) -> list[dict]:

        tasks = [
            self.execute_agent(
                agent_id=assignment["agent_id"],
                objective=assignment["objective"]
            )
            for assignment in assignments
        ]

        results = await asyncio.gather(
            *tasks,
            return_exceptions=True
        )

        collected_results = []

        for assignment, result in zip(assignments, results):

            if isinstance(result, Exception):
                collected_results.append({
                    "agent_id": assignment["agent_id"],
                    "objective": assignment["objective"],
                    "status": "error",
                    "error": str(result)
                })
            else:
                collected_results.append(result)

        return collected_results

    # INTER-AGENT COMMUNICATION

    def send_message(
        self,
        sender_id: str,
        recipient_id: str,
        content,
        message_type: str = "information"
    ):

        message = AgentMessage(
            sender_id=sender_id,
            recipient_id=recipient_id,
            content=content,
            message_type=message_type
        )

        self.communication.send(message)

    def receive_messages(self, agent_id: str) -> list[AgentMessage]:
        return self.communication.receive(agent_id)

    # SHARED CONTEXT

    def publish_finding(
        self,
        collaboration_id: str,
        agent_id: str,
        content,
        category: str = "general"
    ):

        self.shared_context.add_finding(
            collaboration_id=collaboration_id,
            agent_id=agent_id,
            content=content,
            category=category
        )

    def get_shared_findings(
        self,
        collaboration_id: str,
        category: str | None = None
    ):

        return self.shared_context.get_findings(
            collaboration_id=collaboration_id,
            category=category
        )

    # TASK DELEGATION

    async def delegate_task(
        self,
        collaboration_id: str,
        required_skill: str,
        objective: str
    ) -> dict:

        candidates = self.agent_registry.find_by_skill(required_skill)

        if not candidates:
            raise ValueError(
                f"No agent available with skill: {required_skill}"
            )

        agent = candidates[0]

        result = await self.execute_agent(
            agent_id=agent.id,
            objective=objective
        )

        if result["status"] == "completed":
            self.publish_finding(
                collaboration_id=collaboration_id,
                agent_id=agent.id,
                content=result["findings"],
                category=required_skill
            )

        return result

    # CONFLICT RESOLUTION

    async def resolve_conflicts(self, collaboration_id: str) -> dict:

        findings = self.get_shared_findings(collaboration_id)

        if not findings:
            return {
                "conflicts": [],
                "resolved_claims": [],
                "unresolved_claims": [],
                "reasoning": "No findings available."
            }

        return await self.conflict_resolver.resolve(findings)

    # RESULT AGGREGATION

    async def aggregate_results(
        self,
        objective: str,
        agent_results: list[dict],
        conflict_resolution: dict
    ) -> dict:

        return await self.aggregator.aggregate(
            objective=objective,
            agent_results=agent_results,
            conflict_resolution=conflict_resolution
        )

    # MAIN COLLABORATION WORKFLOW

    async def run_collaboration(
        self,
        collaboration_id: str,
        objective: str,
        assignments: list[dict]
    ) -> dict:

        if not assignments:
            raise ValueError("Collaboration requires agent assignments.")

        self.shared_context.clear(collaboration_id)

        agent_results = await self.execute_parallel(assignments)

        for result in agent_results:
            if result["status"] == "completed":
                self.publish_finding(
                    collaboration_id=collaboration_id,
                    agent_id=result["agent_id"],
                    content=result["findings"],
                    category="general"
                )

        conflict_resolution = await self.resolve_conflicts(
            collaboration_id
        )

        final_result = await self.aggregate_results(
            objective=objective,
            agent_results=agent_results,
            conflict_resolution=conflict_resolution
        )

        return {
            "collaboration_id": collaboration_id,
            "objective": objective,
            "agent_results": agent_results,
            "shared_findings": self.get_shared_findings(
                collaboration_id
            ),
            "conflict_resolution": conflict_resolution,
            "final_result": final_result
        }

    # AUTONOMOUS COLLABORATION WITH AGENT SELECTION

    async def run_autonomous_collaboration(
        self,
        collaboration_id: str,
        objective: str,
        selected_agent_ids: list[str] | None = None
    ) -> dict:

        available_agents = self.agent_registry.list_agents()

        if selected_agent_ids is not None:

            if not selected_agent_ids:
                raise ValueError("Select at least one agent.")

            selected_ids = set(selected_agent_ids)

            if len(selected_ids) != len(selected_agent_ids):
                raise ValueError("Selected agent IDs must be unique.")

            available_agents = [
                agent
                for agent in available_agents
                if agent.id in selected_ids
            ]

            if len(available_agents) != len(selected_ids):
                raise ValueError(
                    "One or more selected agents do not exist."
                )

        assignments = await self.delegator.create_assignments(
            objective=objective,
            available_agents=available_agents
        )

        result = await self.run_collaboration(
            collaboration_id=collaboration_id,
            objective=objective,
            assignments=assignments
        )

        result["assignments"] = assignments

        return result