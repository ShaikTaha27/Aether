import json

from app.llm.openai_provider import OpenAIProvider


class ConflictResolver:

    def __init__(self):
        self.llm = OpenAIProvider()

    async def resolve(self, findings: list[dict]) -> dict:

        messages = [
            {
                "role": "system",
                "content": (
                    "Your are AETHER's conflict resolution engine.\n"
                    "Analyse findings from multiple agents.\n"
                    "Identify contradictions and evaluate their evidence.\n"
                    "Do not assume that the majority is correct.\n"
                    "Never fabricate evidence.\n"
                    "If a conflict cannot be resolved, explicitly"
                    "state that it remains unresolved.\n\n"
                    "Return JSON  with these fields:\n"
                    "{"
                    '"conflicts":[],'
                    '"resolved_claims:[],'
                    '"unresolved_claims":[]',
                    '"reasoning": "..."'
                    "}"
                )
            },
            {
                "role": "user",
                "content": json.dumps(findings, default=str)
            }
        ]

        response = await self.llm.generate(
            messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Conflict resolver returned empty response.")

        result = json.loads(content)

        if not isinstance(result, dict):
            raise ValueError("Invalid conflict resolution response.")

        return result