import json
from dataclasses import dataclass, field
from typing import Any

from app.llm.openai_provider import OpenAIProvider


@dataclass
class Correction:
    should_retry: bool
    strategy: str
    reason: str
    corrected_arguments: dict | None = None
    replan_required: bool = False
    lessons_applied: list[str] = field(default_factory=list)


class SelfCorrectionEngine:

    def __init__(self, infrastructure=None):
        self.llm = infrastructure or OpenAIProvider()

    async def correct(
        self,
        decision: dict,
        reflection: dict,
        execution_context: dict
    ) -> Correction:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a self-correction engine for an AI agent. "
                    "Analyze the failed execution and determine whether "
                    "the agent should retry, change its strategy, or replan. "
                    "Return valid JSON containing: should_retry, strategy, "
                    "reason, corrected_arguments, replan_required, "
                    "lessons_applied."
                )
            },
            {
                "role": "user",
                "content": json.dumps({
                    "decision": decision,
                    "reflection": reflection,
                    "execution_context": execution_context
                }, default=str)
            }
        ]

        response = await self.llm.generate(
            messages=messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Correction engine returned an empty response.")

        try:
            data = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Correction engine returned invalid JSON."
            ) from error

        if not isinstance(data, dict):
            raise ValueError("Correction response must be a JSON object.")

        required_fields = {
            "should_retry",
            "strategy",
            "reason",
            "corrected_arguments",
            "replan_required",
            "lessons_applied"
        }

        if set(data) != required_fields:
            raise ValueError(
                "Correction response contains missing or unexpected fields."
            )

        if not isinstance(data["should_retry"], bool):
            raise ValueError("should_retry must be a boolean.")

        if not isinstance(data["replan_required"], bool):
            raise ValueError("replan_required must be a boolean.")

        if not isinstance(data["strategy"], str):
            raise ValueError("strategy must be a string.")

        if not isinstance(data["reason"], str):
            raise ValueError("reason must be a string.")

        if (
            data["corrected_arguments"] is not None
            and not isinstance(data["corrected_arguments"], dict)
        ):
            raise ValueError("corrected_arguments must be an object or null.")

        if (
            not isinstance(data["lessons_applied"], list)
            or not all(isinstance(item, str) for item in data["lessons_applied"])
        ):
            raise ValueError("lessons_applied must be a list of strings.")

        return Correction(**data)
