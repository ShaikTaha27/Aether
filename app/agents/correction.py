import json
from dataclasses import dataclass, field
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

    def __init__(self):

        self.llm = OpenAIProvider()

    async def correct(
            self,
            decision: dict,
            reflection: dict,
            execution_context: dict,

    ) -> Correction:

        messages = [
            {
                "role": "system",
                "content": (
                    "Your are AETHER's Self-Correction Engine.\n\n"
                    "Analyze the agent's decision, reflection,"
                    "and execution context.\n"
                    "Determine the best corrective action.\n\n"

                    "Rules:\n"
                    "- Never repeat a failed approach without justification.\n "
                    "- Retry only when recovery is reasonably possible.\n"
                    "- Correct tool arguments when necessary.\n"
                    "- Request replanning when the current approach is unsuitable.\n"
                    "- Never fabricate execution evidence.\n"
                    "- Do not claim an action succeeded without evidence.\n\n"

                    "Return JSON conatining:\n"
                    "should_retry, strategy, reason,"
                    "corrected_arguments, replan_requried,"
                    "lessons_applied."
                )
            },
            {
                "role": "user",
                "contnet": json.dumps({
                    "decision": decision,
                    "reflection": reflection,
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
            raise ValueError("Correction response is empty.")

        data = json.loads(content)

        if not isinstance(data, dict):
            raise ValueError("Correction must b a JSON objective.")

        if not isinstance(data.get("should_retry"), bool):
            raise ValueError("Invalid retry decision.")

        if not isinstance(data.get("replan_required"), bool):
            raise ValueError("Invalid replanning decisions.")

        return Correction(**data)