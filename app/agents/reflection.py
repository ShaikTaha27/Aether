from dataclasses import dataclass, field
import json

from app.llm.openai_provider import OpenAIProvider


@dataclass
class Reflection:
    assessment: str
    expected_outcome: str
    actual_outcome: str

    success: bool

    lessons: list[str] = field(default_factory=list)

    suggested_adjustment: str | None = None


class ReflectionEngine:

    def __init__(self):
        self.llm = OpenAIProvider()

    async def reflect(
        self,
        decision: dict,
        actual_outcome: dict
    ) -> Reflection:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are AETHER's Reflection Engine. "
                    "Evaluate the agent's previous decision "
                    "against its actual execution outcome. "
                    "Identify failures, lessons, and improvements. "
                    "Never invent execution evidence. "
                    "Return only valid JSON with these fields: "
                    "assessment, expected_outcome, actual_outcome, "
                    "success, lessons, suggested_adjustment."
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
            messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Reflection response is empty.")

        data = json.loads(content)

        if not isinstance(data, dict):
            raise ValueError("Reflection must be a JSON object.")

        if not isinstance(data.get("success"), bool):
            raise ValueError("Invalid reflection success value.")

        return Reflection(**data)