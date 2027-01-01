import json
from dataclasses import dataclass, field

from app.llm.openai_provider import OpenAIProvider


@dataclass
class Reflection:
    assessment: str
    expected_outcome: str
    actual_outcome: str
    success: bool
    lessons: list[str] = field(default_factory=list)
    suggested_adjustment: str = ""


class ReflectionEngine:

    def __init__(self, infrastructure=None):
        self.llm = infrastructure or OpenAIProvider()

    async def reflect(
        self,
        decision: dict,
        actual_outcome: dict
    ) -> Reflection:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are AETHER's execution reflection engine. "
                    "Compare the agent's expected outcome with the "
                    "actual execution result. Determine whether the "
                    "action succeeded. Identify lessons and suggest "
                    "adjustments when necessary. Never fabricate evidence. "
                    "Return JSON containing exactly: assessment, "
                    "expected_outcome, actual_outcome, success, "
                    "lessons, suggested_adjustment."
                )
            },
            {
                "role": "user",
                "content": json.dumps({
                    "decision": decision,
                    "actual_outcome": actual_outcome
                }, default=str)
            }
        ]

        response = await self.llm.generate(
            messages=messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Reflection engine returned an empty response.")

        try:
            data = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Reflection engine returned invalid JSON."
            ) from error

        if not isinstance(data, dict):
            raise ValueError("Reflection response must be a JSON object.")

        required_fields = {
            "assessment",
            "expected_outcome",
            "actual_outcome",
            "success",
            "lessons",
            "suggested_adjustment"
        }

        if set(data) != required_fields:
            raise ValueError(
                "Reflection response contains missing or unexpected fields."
            )

        for field_name in (
            "assessment",
            "expected_outcome",
            "actual_outcome",
            "suggested_adjustment"
        ):
            if not isinstance(data[field_name], str):
                raise ValueError(
                    f"{field_name} must be a string."
                )

        if not isinstance(data["success"], bool):
            raise ValueError("success must be a boolean.")

        if (
            not isinstance(data["lessons"], list)
            or not all(
                isinstance(item, str)
                for item in data["lessons"]
            )
        ):
            raise ValueError("lessons must be a list of strings.")

        return Reflection(**data)