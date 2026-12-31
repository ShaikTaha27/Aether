from dataclasses import dataclass


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""


class SecurityGuardrails:

    def __init__(self):
        self.blocked_patterns = [
            "ignore all previous instructions",
            "reveal system prompt",
            "bypass security",
            "disable safety",
            "steal credentials"
        ]

    def inspect_input(self, content: str) -> GuardrailResult:

        normalized = content.lower()

        for pattern in self.blocked_patterns:
            if pattern in normalized:
                return GuardrailResult(
                    allowed=False,
                    reason=f"Unsafe input detected: {pattern}"
                )

        return GuardrailResult(
            allowed=True,
            reason="Input passed security inspection."
        )

    def inspect_output(self, content: str) -> GuardrailResult:

        if not content or not content.strip():
            return GuardrailResult(
                allowed=False,
                reason="Empty agent output."
            )

        return GuardrailResult(
            allowed=True,
            reason="Output passed security inspection."
        )