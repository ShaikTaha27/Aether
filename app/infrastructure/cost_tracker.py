from dataclasses import dataclass, field
from typing import Any

from app.infrastructure.models import ModelConfig


@dataclass
class UsageRecord:

    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost: float


class CostTracker:

    def __init__(self):
        self.records: list[UsageRecord] = []

    def record(
        self,
        model: ModelConfig,
        input_tokens: int,
        output_tokens: int
    ) -> UsageRecord:

        cost = (
            input_tokens / 1000 * model.input_cost_per_1k
            + output_tokens / 1000 * model.output_cost_per_1k
        )

        usage = UsageRecord(
            model=model.name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost=round(cost, 8)
        )

        self.records.append(usage)

        return usage

    def get_total_cost(self) -> float:

        return round(
            sum(record.cost for record in self.records),
            8
        )

    def get_total_tokens(self) -> int:

        return sum(
            record.total_tokens for record in self.records
        )

    def get_model_usage(self) -> dict[str, dict[str, Any]]:

        usage = {}

        for record in self.records:

            if record.model not in usage:
                usage[record.model] = {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0
                }

            entry = usage[record.model]

            entry["input_tokens"] += record.input_tokens
            entry["output_tokens"] += record.output_tokens
            entry["total_tokens"] += record.total_tokens
            entry["cost"] += record.cost

        for entry in usage.values():
            entry["cost"] = round(entry["cost"], 8)

        return usage