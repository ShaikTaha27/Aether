import json
from dataclasses import dataclass, field


@dataclass
class GoalVerification:
    achieved: bool
    assessment: str
    evidence: list[str] = field(default_factory=list)
    missing_requirements: list[str] = field(default_factory=list)
    next_action: str = "continue"


class GoalVerifier:

    VALID_ACTIONS = {"finish", "continue", "replan"}

    def __init__(self, infrastructure):
        self.infrastructure = infrastructure

    async def verify(
        self,
        objective: str,
        execution_context: dict
    ) -> GoalVerification:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a goal verification engine. "
                    "Evaluate whether the agent has achieved its objective. "
                    "Return a JSON object containing exactly: achieved, "
                    "assessment, evidence, missing_requirements, next_action. "
                    "achieved must be a boolean. "
                    "evidence and missing_requirements must be lists of strings. "
                    "next_action must be finish, continue, or replan."
                )
            },
            {
                "role": "user",
                "content": json.dumps({
                    "objective": objective,
                    "execution_context": execution_context
                }, default=str)
            }
        ]

        response = await self.infrastructure.generate(
            messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Goal verifier returned an empty response.")

        try:
            data = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Goal verifier returned invalid JSON."
            ) from error

        if not isinstance(data, dict):
            raise ValueError("Verification response must be an object.")

        required_fields = {
            "achieved",
            "assessment",
            "evidence",
            "missing_requirements",
            "next_action"
        }

        if set(data) != required_fields:
            raise ValueError(
                "Verification response has missing or unexpected fields."
            )

        if not isinstance(data["achieved"], bool):
            raise ValueError("achieved must be a boolean.")

        if not isinstance(data["assessment"], str):
            raise ValueError("assessment must be a string.")

        for field_name in ("evidence", "missing_requirements"):
            if (
                not isinstance(data[field_name], list)
                or not all(
                    isinstance(item, str)
                    for item in data[field_name]
                )
            ):
                raise ValueError(f"{field_name} must be a list of strings.")

        if data["next_action"] not in self.VALID_ACTIONS:
            raise ValueError("Invalid verification next_action.")

        return GoalVerification(**data)
