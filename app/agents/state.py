from dataclasses import dataclass, field
from typing import Any
from datetime import datetime, timezone


def current_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AgentState:
    objective: str

    plan: list[dict] = field(default_factory=list)
    current_task: dict | None = None

    completed_tasks: list[dict] = field(default_factory=list)
    failed_tasks: list[dict] = field(default_factory=list)

    status: str = "initialized"
    iteration: int = 0
    error: str | None = None
    final_response: str | None = None

    messages: list[dict[str, Any]] = field(default_factory=list)
    findings: list[dict[str, Any]] = field(default_factory=list)
    observation: list[dict[str, Any]] = field(default_factory=list)

    decision_history: list[dict[str, Any]] = field(default_factory=list)
    reflection_history: list[dict[str, Any]] = field(default_factory=list)
    execution_history: list[dict[str, Any]] = field(default_factory=list)
    tool_history: list[dict[str, Any]] = field(default_factory=list)
    recovery_history: list[dict[str, Any]] = field(default_factory=list)

    created_at: str = field(default_factory=current_timestamp)
    updated_at: str = field(default_factory=current_timestamp)

    @property
    def update_at(self):
        return self.updated_at

    @update_at.setter
    def update_at(self, value):
        self.updated_at = value

    @property
    def observations(self):
        return self.observation

    def get_task(self, task_id):
        return next(
            (task for task in self.plan if task["id"] == task_id),
            None
        )

    def get_ready_tasks(self):
        completed_ids = {
            task["id"]
            for task in self.plan
            if task["status"] == "completed"
        }

        return [
            task
            for task in self.plan
            if task["status"] == "pending"
            and all(
                dependency in completed_ids
                for dependency in task["depends_on"]
            )
        ]

    def start_task(self, task_id):
        task = self.get_task(task_id)

        if task is None:
            raise ValueError(f"Task {task_id} does not exist.")

        if task not in self.get_ready_tasks():
            raise ValueError(f"Task {task_id} is not ready to execute.")

        task["status"] = "running"
        self.current_task = task
        self.updated_at = current_timestamp()

    def complete_task(self, task_id):
        task = self.get_task(task_id)

        if task is None or task["status"] != "running":
            raise ValueError(f"Task {task_id} is not running.")

        task["status"] = "completed"

        if task not in self.completed_tasks:
            self.completed_tasks.append(task)

        self.current_task = None
        self.updated_at = current_timestamp()

    def completed_task(self, task_id):
        return self.complete_task(task_id)

    def fail_task(self, task_id, reason):
        task = self.get_task(task_id)

        if task is None or task["status"] != "running":
            raise ValueError(f"Task {task_id} is not running.")

        task["status"] = "failed"
        task["error"] = reason

        self.failed_tasks.append({
            "task_id": task_id,
            "reason": reason,
            "timestamp": current_timestamp()
        })

        self.current_task = None
        self.updated_at = current_timestamp()

    def add_finding(self, content, source=None):
        self.findings.append({
            "content": content,
            "source": source,
            "timestamp": current_timestamp()
        })

        self.updated_at = current_timestamp()

    def add_observation(self, content):
        self.observation.append({
            "content": content,
            "timestamp": current_timestamp()
        })

        self.updated_at = current_timestamp()

    @property
    def completed_count(self):
        return len(self.completed_tasks)

    @property
    def failed_count(self):
        return len(self.failed_tasks)

    @property
    def pending_count(self):
        return sum(
            task["status"] == "pending"
            for task in self.plan
        )

    @property
    def pending_coutn(self):
        return self.pending_count

    @property
    def progress(self):
        if not self.plan:
            return 0

        return (self.completed_count / len(self.plan)) * 100
