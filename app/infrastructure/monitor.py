import time

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RequestMetric:

    provider: str
    model: str
    status: str
    duration: float
    input_tokens: int = 0
    output_tokens: int = 0


class InfrastructureMonitor:

    def __init__(self):

        self.metrics: list[RequestMetric] = []

    def record(
        self,
        provider: str,
        model: str,
        status: str,
        duration: float,
        input_tokens: int = 0,
        output_tokens: int = 0
    ):

        metric = RequestMetric(
            provider=provider,
            model=model,
            status=status,
            duration=round(duration, 4),
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )

        self.metrics.append(metric)

        return metric

    def get_summary(self) -> dict[str, Any]:

        total = len(self.metrics)

        successful = sum(
            1 for metric in self.metrics
            if metric.status == "success"
        )

        failed = sum(
            1 for metric in self.metrics
            if metric.status == "failed"
        )

        total_latency = sum(
            metric.duration for metric in self.metrics
        )

        return {
            "total_requests": total,
            "successful_requests": successful,
            "failed_requests": failed,
            "success_rate": round(
                successful / total, 4
            ) if total else 0.0,
            "average_latency": round(
                total_latency / total, 4
            ) if total else 0.0,
            "total_input_tokens": sum(
                metric.input_tokens for metric in self.metrics
            ),
            "total_output_tokens": sum(
                metric.output_tokens for metric in self.metrics
            )
        }

    def get_provider_metrics(self) -> dict[str, dict]:

        providers = {}

        for metric in self.metrics:

            if metric.provider not in providers:
                providers[metric.provider] = {
                    "requests": 0,
                    "successful": 0,
                    "failed": 0,
                    "total_latency": 0.0
                }

            entry = providers[metric.provider]

            entry["requests"] += 1
            entry["total_latency"] += metric.duration

            if metric.status == "success":
                entry["successful"] += 1
            elif metric.status == "failed":
                entry["failed"] += 1

        for entry in providers.values():
            entry["average_latency"] = round(
                entry["total_latency"] / entry["requests"], 4
            )

        return providers

    def clear(self):
        self.metrics.clear()