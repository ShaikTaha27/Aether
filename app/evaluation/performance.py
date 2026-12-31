from dataclasses import dataclass

@dataclass
class PerformanceReport:

    completion_rate: float
    failure_rate: float
    tool_success_rate: float
    execution_efficiency: float
    overall_score: float


class PerformanceEvaluator:

    def evaluate(self, state) -> PerformanceEvaluator:

        completed = len(state.completed_tasks)
        failed = len(state.failed_tasks)
        total = completed + failed

        completion_rate = (
            completed / total if total else 0.0
        )

        failure_rate = (
            failed / total if total else 0.0
        )

        tool_history = state.tool_history

        successful_tools = sum(
            1 for tool in tool_history
            if tool.get("status") == "success"
        )

        total_tools = len(tool_history)

        tool_success_rate = (
            successful_tools / total_tools
            if total_tools else 0.0
        )

        execution_efficiency = (
            completed / state.iteration
            if state.iteration else 0.0
        )

        execution_efficiency = min(
            execution_efficiency, 1.0
        )

        overall_score = (
            completion_rate * 0.40
            + tool_success_rate * 0.30
            + execution_efficiency * 0.30
        )


        return PerformanceReport(
            completion_rate = round(completion_rate, 3),
            failure_rate = round(failure_rate, 3),
            tool_success_rate = round(tool_success_rate, 3),
            execution_efficiency = round(execution_efficiency, 3),
            overall_score = round(overall_score, 3)
        )