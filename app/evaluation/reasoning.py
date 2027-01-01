import json

from dataclasses import dataclass
from typing import Any

from app.llm.openai_provider import OpenAIProvider


@dataclass
class ReasoningReport:

    logical_consistency: float
    evidence_grounding: float
    goal_alignment: float
    reasoning_clarity: float
    overall_score: float
    feedback: str


class ReasoningEvaluator:

    def __init__(self, infrastructure):
        self.infrastructure = infrastructure

    async def evaluate(
        self,
        objective: str,
        decision_history: list[dict[str, Any]]
    ) -> ReasoningReport:

        response = await self.infrastructure.generate(
            [
                {
                    "role": "system",
                    "content": (
                        "You are an expert AI reasoning evaluator. "
                        "Evaluate the agent's decision history against "
                        "its original objective.\n\n"
                        "Score each dimension from 0.0 to 1.0:\n"
                        "- logical_consistency\n"
                        "- evidence_grounding\n"
                        "- goal_alignment\n"
                        "- reasoning_clarity\n\n"
                        "Provide concise feedback.\n"
                        "Return valid JSON containing these four "
                        "scores and a feedback string."
                    )
                },
                {
                    "role": "user",
                    "content": json.dumps({
                        "objective": objective,
                        "decision_history": decision_history
                    }, default=str)
                }
            ],
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Reasoning evaluator returned empty output.")

        result = json.loads(content)

        dimensions = [
            "logical_consistency",
            "evidence_grounding",
            "goal_alignment",
            "reasoning_clarity"
        ]

        for dimension in dimensions:
            score = result.get(dimension)

            if (
                not isinstance(score, (int, float))
                or isinstance(score, bool)
                or not 0.0 <= score <= 1.0
            ):
                raise ValueError(
                    f"Invalid reasoning score: {dimension}"
                )

        overall_score = sum(
            result[dimension] for dimension in dimensions
        ) / len(dimensions)

        return ReasoningReport(
            logical_consistency=result["logical_consistency"],
            evidence_grounding=result["evidence_grounding"],
            goal_alignment=result["goal_alignment"],
            reasoning_clarity=result["reasoning_clarity"],
            overall_score=round(overall_score, 3),
            feedback=str(result.get("feedback", ""))
        )