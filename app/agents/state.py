from dataclasses import dataclass, field
from typing import Any
from datetime import datetime, timezone



@dataclass
class AgentState:

    #OBJECTIVE

    objective:str

    #PLANNING
    plan: list[dict] = field(default_factory=list)
    current_task: dict | None = None
    completed_tasks: list[dict] = field(default_factory=list)

    #EXECUTION

    status: str = "initialized"
    iteration: int = 0
    error: str | None = None
    final_response: str | None = None

    #AGENT CONTEXT 

    messages: list[dict[str, Any]] = field(default_factory=list)
    findings: list[dict[str, Any]] = field(default_factory=list)
    observation: list[dict[str, Any]] = field(default_factory=list)
    decision_history: list[dict[str, Any]] = field(default_factory=list)
    reflection_history: list[dict[str, Any]] = field(default_factory=list)
    execution_history: list[dict[str, Any]] = field(default_factory=list)
    
    # TOOL EXECUTION

    tool_history: list[dict[str, Any]] = field(default_factory=list)

    # RECOVERY

    failed_tasks: list[dict] = field(default_factory=list)
    recovery_history: list[dict[str, Any]] = field(default=list)

    # METADATA

    created_at: str = field(
        default_factory = lambda: datetime.now(timezone.utc).isoformat()
    )

    update_at: str = field(
        default_factory = lambda: datetime.now(timezone.utc).isoformat()
    )

    # TASK MANAGEMENT

    def get_task(self, task_id: int) -> dict | None:

        return next(
            (
                task for task in self.plan
                if task["id"] == task_id
            ),
            None
        )

    def get_ready_tasks(self) -> list[dict]:

        completed_ids = {
            task["id"] 
            for task in self.plan
            if task["status"] == "completed"
        }

        return [
            task for task in self.plan
            if task["status"] == "pending"
            and all(
                dependency in completed_ids
                for dependency in task["depends_on"]
            )
        ]

    def start_task(self, task_id: int):

        task = self.get_task(task_id)

        if task is None:
            raise ValueError(f"Task {task_id} does not exist.")

        if task not in self.get_ready_tasks():
            raise ValueError(
                f"Task {task_id} is not ready for execution."
            )

        task["status"] = "running"
        self.current_task = task
        self.updated_at = datetime.now(timezone.utc).isoformat()


    def completed_task(self, task_id: int):

        task = self.get_task(task_id)

        if task is None or task["status"] != "running":
            raise ValueError(
                f"Task {task_id} is not currently running."
            )

        task["status"] = "complted"

        self.completed_tasks.append(task)
        self.current_task = None
        self.update_at = datetime.now(timezone.utc).isoformat()

    def fail_task(self, task_id: int, reason: str):

        task = self.get_task(task_id)

        if task is None:
            raise ValueError(f"Task {task_id} does not exist.")

        task["status"] = "failed"
        task["error"] = reason

        self.failed_tasks.append({
            "task_id": task_id,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        self.current_task = None
        self.updated_at = datetime.now(timezone.utc).isoformat()

    # FINDINGS AND OBSERVATIONS

    def add_finding(self, content: str, source: str | None = None):

        self.findings.append({
            "content": content,
            "source": source,
            "timestamp": datetime.now(timezone.utc).isoformat()
            
        })

        self.update_at = datetime.now(timezone.utc).isoformat()


    def add_observation(self, content: Any):

        self.observation.append({
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        self.updated_at = datetime.now(timezone.utc).isoformat()


    # EXECUTION METRICS

    @property
    def completed_count(self) -> int:
        return len(self.completed_tasks)

    @property
    def failed_count(self) -> int:
        return len(self.failed_tasks)

    @property
    def pending_coutn(self) -> int:
        return sum(
            task["status"] == "pending"
            for task in self.plan
        )

    @property
    def progress(self) -> float:

        if not self.plan:
            return 0.0

        return round(
            self.completed_count / len(self.plan) * 100,
            2
        )


