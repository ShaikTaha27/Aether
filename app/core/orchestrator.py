from typing import Any
from uuid import uuid4
from datetime import datetime, timezone
import traceback

from app.evaluation.pipeline import EvaluationPipeline


class Orchestrator:

    def __init__(
        self,
        agent_runtime: Any,
        memory_manager: Any,
        knowledge_manager: Any,
        tool_registry: Any,
        collaboration_manager: Any,
        evaluator: Any,
        infrastructure: Any,
    ):
        self.agent_runtime = agent_runtime
        self.memory_manager = memory_manager
        self.knowledge_manager = knowledge_manager
        self.tool_registry = tool_registry
        self.collaboration_manager = collaboration_manager
        self.evaluator = evaluator or EvaluationPipeline()
        self.infrastructure = infrastructure

        # Shared infrastructure for single-agent execution.
        self.agent_runtime.infrastructure = infrastructure

        # Shared infrastructure for collaborative execution.
        self.collaboration_manager.infrastructure = infrastructure

        for runtime in self.collaboration_manager.runtimes.values():
            runtime.infrastructure = infrastructure

    async def execute(
        self,
        task: str,
        agent_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        execution_mode: str = "single",
        execution_id: str | None = None,
    ) -> dict[str, Any]:

        if not task or not task.strip():
            raise ValueError("Task cannot be empty.")

        if execution_mode not in {"single", "collaborative"}:
            raise ValueError("Invalid execution mode.")

        execution_id = execution_id or str(uuid4())

        execution = {
            "execution_id": execution_id,
            "task": task,
            "agent_id": agent_id,
            "metadata": metadata or {},
            "execution_mode": execution_mode,
            "status": "PENDING",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        execution["status"] = "RUNNING"

        try:

            # COLLABORATIVE EXECUTION
            if execution_mode == "collaborative":

                collaboration_result = (
                    await self.collaboration_manager.run_autonomous_collaboration(
                        collaboration_id=execution_id,
                        objective=task
                    )
                )

                execution.update({
                    "status": "COMPLETED",
                    "collaboration": collaboration_result,
                    "response": collaboration_result.get("final_result"),
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                })

            # SINGLE AGENT EXECUTION
            else:

                knowledge_results = self.knowledge_manager.retrieve(
                    query=task,
                    limit=5,
                    candidate_limit=20
                )

                knowledge_context = "\n\n".join(
                    item.content for item in knowledge_results
                )

                result = await self.agent_runtime.execute(
                    task,
                    knowledge_context=knowledge_context or None
                )

                evaluation_report = await self.evaluator.evaluate(
                    objective=task,
                    state=result
                )

                execution.update({
                    "status": result.status,
                    "agent_id": agent_id or self.agent_runtime.agent.id,
                    "response": result.final_response,
                    "findings": result.findings,
                    "messages": result.messages,
                    "tool_history": result.tool_history,
                    "completed_tasks": result.completed_tasks,
                    "failed_tasks": result.failed_tasks,
                    "iteration": result.iteration,
                    "error": result.error,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "plan": result.plan,
                    "current_task": result.current_task,
                    "observations": result.observation,
                    "recovery_history": result.recovery_history,
                    "evaluation": evaluation_report
                })

        except Exception as exc:
            traceback.print_exc()


            execution.update({
                "status": "FAILED",
                "error": str(exc),
                "completed_at": datetime.now(timezone.utc).isoformat(),
            })

        return execution