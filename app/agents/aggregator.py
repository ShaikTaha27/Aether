import json

from app.llm.openai_provider import OpenAIProvider


class ResultAggregator:

    def __init__(self):
        self.llm = OpenAIProvider()

    async def aggregate(
            self,
            objective: str,
            agent_results: list[dict],
            conflict_resolution: dict
    ) -> dict:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are AETHER's result aggregation engine.\n\n"
                    "Combine the results produced by multiple specialist agents"
                    "into one coherent response.\n"
                    "Preserve important findings and supporting evidence.\n"
                    "Identify incomplete work and faild agents.\n"
                    "Respect unresolved conflicts. Never present disputed"
                    "claims as established facts.\n"
                    "Do not fabricate information or evidence.\n\n"
                    "Return JSON with these fields:\n"
                    "{"
                    '"final_response": "...",'
                    '"Key_findings":[],'
                    '"limitations": [],'
                    '"unresolved_conflicts":[],'
                    '"completion_status": "completed or partial"'
                    "}"
                )
            },
            {
                "role": "user",
                "content": json.dumps({
                    "objective": objective,
                    "agent_results": agent_results,
                    "conflict_resolution": conflict_resolution
                }, default=str)
            }
        ]

        response = await self.llm.generate(
            messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Aggregator returned an empty response.")

        result = json.loads(content)

        if not isinstance(result,dict):
            raise ValueError("Invalid aggregation response.")

        return result