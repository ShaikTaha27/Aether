from dataclasses import dataclass


@dataclass
class ReliabilityReport:

    tool_success_rate: float
    tool_failure_rate: float
    retry_rate: float
    recovery_rate: float
    reliability_score: float


class ReliabilityEvaluator:

    def evaluate(self, state) -> ReliabilityReport:

        tools = state.tool_history

        total_tools = len(tools)

        successful = sum(
            1 for tool in tools
            if tool.get("status") == "success"
        )

        failed = sum(
            1 for tool in tools
            if tool.get("status") == "failed"
        )

        retried = sum(
            1 for tool in tools
            if tool.get("attempt", 1) > 1
        )

        tool_success_rate = (
            successful / total_tools
            if total_tools else 1.0
        )

        tool_failure_rate = (
            failed / total_tools
            if total_tools else 0.0
        )

        retry_rate = (
            retried / total_tools
            if total_tools else 0.0
        )

        recoveries = state.recovery_history

        recovery_attempts = len(recoveries)

        successful_recoveries = sum(
            1 for recovery in recoveries
            if recovery.get("should_retry")
            and recovery.get("lessons_applied")
        )

        recovery_rate = (
            successful_recoveries / recovery_attempts
            if recovery_attempts else 1.0
        )

        reliability_score = (
            tool_success_rate * 0.50
            + (1 - tool_failure_rate) * 0.25
            + (1 - retry_rate) * 0.15
            + recovery_rate * 0.10
        )

        return ReliabilityReport(
            tool_success_rate=round(tool_success_rate, 3),
            tool_failure_rate=round(tool_failure_rate, 3),
            retry_rate=round(retry_rate, 3),
            recovery_rate=round(recovery_rate, 3),
            reliability_score=round(reliability_score, 3)
        )