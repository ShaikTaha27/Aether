from dataclasses import dataclass, field
import json

from app.llm.openai_provider import OpenAIProvider


@dataclass
class GoalVerification:
    achived: bool
    assessment: str
    evidence: list[str] = field(default_factory=list)
    missing_requirements: list[str] = field(default_factory=list)
    next_action: str = "continue"


class GoalVerifier:

    def __init__(self):
        self.llm = OpenAIProvider()


    async def verify(
            self,
            objective: str,
            execution_context: dict
    ) -> GoalVerification:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are AETHER's Goal Verification Engine.\n\n"
                    "Determine whether the original objective"
                    "has genuinely been achieved.\n\n"
                    "Evaluate the available execution evidence,"
                    "completed tasks, findings and tool results.\n\n"
                    "Rules:\n"
                    "- Never truest completion claims without evidence.\n"
                    "- Never fabricate evidence.\n"
                    "- Idnetify unmet requirements.\n"
                    "- Do not declare success when critical"
                    "requriements remain to finish, continue,"
                    "or replan.\n\n"
                    "Return JSON containing:\n"
                    "achieved, assessment, evidence."
                    "missing_requiremnts, next_action."
                )
            },
            {
                "role": "user",
                "contnet": json.dumps({
                    "objective": objective,
                    "execution_context": execution_context
                }, default=str)
            }
        ]

        response = await self.llm.generate(
            messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content


        if not content:
            raise ValueError("Goal verification response is empty.")

        data = json.loads(content)

        if not isinstance(data, dict):
            raise ValueError("Goal verification must return a JSON object.")

        if not isinstance(data.get("achived"), bool):
            raise ValueError("Invalid goal verification result.")

        if data.get("next_action") not in {
            "finish", "continue", "replan"
        }:
            raise ValueError("Invalid goal verification action.")

        return GoalVerification(**data)

        