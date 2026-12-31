import json

from dataclasses import dataclass

from app.llm.provider import LLMProvider
from app.Knowledge.grounded_generation import GroundedAnswer
from app.Knowledge.context_assembler import AssembledContext

@dataclass
class ClaimVerification:
    claim: str
    verdict: str
    explaination: str


@dataclass
class EvidenceVerificationReport:
    verification: list[ClaimVerification]

    @property
    def supported_count(self) -> int:
        return sum(
            item.verdict == "supported"
            for item in self.verifications
        )

    @property
    def unsupported_coutn(self) -> int:
        return sum(
            item.verdict == "unsupported"
            for item in self.verification
        )

    @property
    def uncertain_count(self) -> int:
        return sum(
            item.verdict == "uncertain"
            for item in self.verification
        )

    @property
    def is_fully_supported(self) ->bool:
        return(
            bool(self.verification)
            and self.unsupported_count == 0
            and self.uncertain_count == 0
        )

class EvidenceVerifier:

    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider

    async def verify(
            self,
            answer: GroundedAnswer,
            context: AssembledContext
    ) -> EvidenceVerificationReport:

        if not answer.answer.strip():
            raise ValueError("Answer cannot be empty.")

        if not context.text.strip():
            raise ValueError("Evidence context cannot be empty.")

        messages = [
            {
                "role": "system",
                "content": """
You are evidence verification system.

Your task is to evaluate factual calims in an answer
against the supplied evidence.

For each factual claim:

1. Determine whether the evidence directly support it.
2. Identify claims that contradict the evidence.
3. Mark claims that cannot be established from the evidence
    as uncertain.

Use exactly these verdicts:

- supported
- unsupported
- uncertain

Do not use external knowledge.
Do not assume that a claim is ture merely because
it sounds reasonable.

Return valid JSON:

{
    "verification": [
        {
            "claim": "Python is a programming language.",
            "verdict": "supported",
            "explaination": "The supplied evidence expliciltly identifies Python as a programming language."
        }
    ]
}
Evaluate all factual claims individually.
"""
            },
            {
                "role": "user",
                "content": f"""

ANSWER:
{answer.answer}

AVAILABLE EVIDENCE:
{context.text}

Evalute the factual claims in the answer.
"""
            }
        ]

        response = await self.llm_provider.generate(
            messages=messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content


        if not content:
            raise ValueError(
                "Evidence verification returned an empty response."
            )

        result = json.loads(content)

        if not isinstance(result,dict):
            raise ValueError(
                "Verification response must be a JSON object."
            )

        raw_verification = result.get("verification")

        if not isinstance(raw_verification, list):
            raise ValueError(
                "Verification results must be a list."
            )

        verifications = []

        for item in raw_verification:

            if not isinstance(item,dict):
                continue

            claim = item.get("claim")
            verdict = item.get("verdict")
            explanation = item.get("explanation", "")

            if not isinstance(claim,str) or not claim.strip():
                continue

            if verdict not in {
                "supported",
                "unsupported",
                "uncertain"
            }:
                raise ValueError(
                    f"Invalid verification verdict: {verdict}"
                )

            verifications.append(
                ClaimVerification(
                    claim=claim.strip(),
                    verdict=verdict,
                    explanation = str(explanation)

                )
            )

        return EvidenceVerificationReport(
            verifications=verifications
        )