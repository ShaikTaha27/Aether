from dataclasses import dataclass
from typing import Any


@dataclass
class ExecutionSnapshot:
    status: str
    iteration: int
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    pending_tasks: int
    total_tool_calls: int
    findings_count: int
    observations_count: int


class ExecutionMonitor:

    def capture(self, state: Any) -> ExecutionSnapshot:

        tasks = state.plan
        completed = state.completed_tasks
        failed = state.failed_tasks

        return ExecutionSnapshot(
            status=state.status,
            iteration=state.iteration,
            total_tasks=len(tasks),
            completed_tasks=len(completed),
            failed_tasks=len(failed),
            pending_tasks=sum(
                task.get("status") == "pending"
                for task in tasks
            ),
            total_tool_calls=len(state.tool_history),
            findings_count=len(state.findings),
            observations_count=len(state.observation)
        )
