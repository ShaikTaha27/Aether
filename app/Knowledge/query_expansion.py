import json

from app.llm.provider import LLMProvider


class QueryExpander:

    def __init__(
        self,
        llm_provider: LLMProvider,
        max_expansions: int = 3
    ):

        if max_expansions <= 0:
            raise ValueError("Maximum expansions must be positive")

        self.llm_provider = llm_provider
        self.max_expansions = max_expansions

    async def expand(
        self,
        query: str
    ) -> list[str]:

        if not query.strip():
            raise ValueError("Query cannot be empty")

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a search query expansion system. "
                    "Generate alternative search queries that "
                    "preserve the original intent while exploring "
                    "different terminology and relevant concepts. "
                    "Do not answer the query. "
                    "Avoid redundant or unrelated variations. "
                    "Return JSON containing a 'queries' array "
                    "of strings."
                )
            },
            {
                "role": "user",
                "content": (
                    f"Original query:\n{query}\n\n"
                    f"Generate at most {self.max_expansions} "
                    "alternative search queries."
                )
            }
        ]

        response = await self.llm_provider.generate(
            messages=messages,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Query expansion returned an empty response")

        result = json.loads(content)

        if not isinstance(result, dict):
            raise ValueError("Expansion response must be a JSON object")

        expanded_queries = result.get("queries")

        if not isinstance(expanded_queries, list):
            raise ValueError("Expansion response must contain a queries list")

        queries = [query.strip()]
        seen = {query.strip().casefold()}

        for expanded_query in expanded_queries:

            if not isinstance(expanded_query, str):
                continue

            expanded_query = expanded_query.strip()

            if not expanded_query:
                continue

            normalized = expanded_query.casefold()

            if normalized in seen:
                continue

            seen.add(normalized)
            queries.append(expanded_query)

            if len(queries) > self.max_expansions:
                break

        return queries