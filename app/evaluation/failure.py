from dataclasses import dataclass, field
from collections import Counter
from typing import Any


@dataclass
class FailureReport:

    total_failures: int
    failure_categories: dict[str, int]
    recurring_failures: list[str]
    failure_details: list[dict[str, Any]] = field(
        default_factory=list
    )


class FailureAnalyzer:

    def analyze(self, state) -> FailureReport:

        failures = []

        for tool in state.tool_history:
            if tool.get("status") == "failed":
                failures.append({
                    "source": "tool_execution",
                    "name": tool.get("tool", "unknown"),
                    "error": tool.get("error", "Unknown error")
                })

        for task in state.failed_tasks:
            failures.append({
                "source": "task_execution",
                "name": task.get("description", "unknown"),
                "error": task.get("error", "Task failed")
            })

        categories = Counter()

        for failure in failures:
            error = failure["error"].lower()

            if "timeout" in error:
                category = "timeout"
            elif "permission" in error or "denied" in error:
                category = "permission"
            elif "validation" in error or "invalid" in error:
                category = "validation"
            elif "connection" in error or "network" in error:
                category = "network"
            else:
                category = "execution"

            categories[category] += 1

            failure["category"] = category

        recurring = [
            category
            for category, count in categories.items()
            if count > 1
        ]

        return FailureReport(
            total_failures=len(failures),
            failure_categories=dict(categories),
            recurring_failures=recurring,
            failure_details=failures
        )