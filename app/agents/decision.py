from dataclasses import dataclass, field
from typing import Literal


@dataclass
class AgentDecision:

    action: Literal[
        "continue",
        "finish",
        "call_tool",
        "complete_task",
        "replan"
    ]

    reasoning: str

    evidence: list[str] = field(default_factory=list)
    expected_outcome: str = ""
    confidence: float = 0.5

    response: str | None = None
    tool_name: str | None = None
    tool_arguments: dict | None = None


def get_decision_schema():

    return {
        "type": "json_schema",
        "json_schema": {
            "name": "agent_decision",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "continue",
                            "finish",
                            "call_tool",
                            "complete_task",
                            "replan"
                        ]
                    },
                    "reasoning": {
                        "type": "string"
                    },
                    "evidence": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },
                    "expected_outcome": {
                        "type": "string"
                    },
                    "confidence": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 1
                    },
                    "response": {
                        "type": ["string", "null"]
                    },
                    "tool_name": {
                        "type": ["string", "null"]
                    },
                    "tool_arguments": {
                        "type": ["object", "null"],
                        "additionalProperties": True
                    }
                },
                "required": [
                    "action",
                    "reasoning",
                    "evidence",
                    "expected_outcome",
                    "confidence",
                    "response",
                    "tool_name",
                    "tool_arguments"
                ],
                "additionalProperties": False
            }
        }
    }