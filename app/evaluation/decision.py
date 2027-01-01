import json

from dataclasses import dataclass
from typing import Any

from app.llm.openai_provider import OpenAIProvider


@dataclass
class DecisionReport:

    action_appropriateness: float
    confidence_calibration: float
    evidence_sufficiency: float
    outcome_alignment: float
    overall_score: float
    feedback: str


class DecisionEvaluator:

    def __init__(self, infrastructure):
        self.infrastructure = infrastructure

    async def evaluate(
        self,
        objective: str,
        decision_history: list[dict[str, Any]],
        execution_history: list[dict[str, Any]]
    ) -> DecisionReport:

        response = await self.infrastructure.generate(
            [
                {
                    "role": "system",
                    "content": (
                        "You are an expert AI decision evaluator.\n"
                        "Evaluate the agent's decisions against its "
                        "objective and actual execution history.\n\n"
                        "Score each dimension from 0.0 to 1.0:\n"
                        "- action_appropriateness\n"
                        "- confidence_calibration\n"
                        "- evidence_sufficiency\n"
                        "- outcome_alignment\n\n"
                        "Return valid JSON containing all four scores "
                        "and a concise feedback string."
                    )
                },
                {
                    "role": "user",
                    "content": json.dumps({
                        "objective": objective,
                        "decision_history": decision_history,
                        "execution_history": execution_history
                    }, default=str)
                }
            ],
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Decision evaluator returned empty output.")

        result = json.loads(content)

        dimensions = [
            "action_appropriateness",
            "confidence_calibration",
            "evidence_sufficiency",
            "outcome_alignment"
        ]

        for dimension in dimensions:
            score = result.get(dimension)

            if (
                not isinstance(score, (int, float))
                or isinstance(score, bool)
                or not 0.0 <= score <= 1.0
            ):
                raise ValueError(
                    f"Invalid decision score: {dimension}"
                )

        overall_score = sum(
            result[dimension] for dimension in dimensions
        ) / len(dimensions)

        return DecisionReport(
            action_appropriateness=result["action_appropriateness"],
            confidence_calibration=result["confidence_calibration"],
            evidence_sufficiency=result["evidence_sufficiency"],
            outcome_alignment=result["outcome_alignment"],
            overall_score=round(overall_score, 3),
            feedback=str(result.get("feedback", ""))
        )