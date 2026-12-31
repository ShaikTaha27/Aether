from dataclasses import dataclass
from app.llm.provider import LLMProvider
from app.Knowledge.context_assembler import AssembledContext

@dataclass
class GroundedAnswer:
    answer: str
    sources: list[dict]
    context_tokens: int

class GroundedGenerator:

    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider

    async def generate(
            self,
            query: str,
            context: AssembledContext
    ) -> GroundedAnswer:

        if not query.strip():
            raise ValueError("Knowledge context be empty.")

        messages = [
            {
                "role": "system",
                "content": """
Your are AETHER's grounded knowledge assistant.

Answer teh user's question using ONLY THE supplied evidence.


RULES:
1. Do not invent facts or unsupported information.
2. if the evidence is insufficient, explicitly say so.
3. Distinguish established facts from reasonable interpretations.
4. Cite supporting document chunks using this format:
    [Source: document_id | Chunk: chunk_id]
5. Do not fabricate source identifiers.
6. Knowledge graph relationships may provide additional
    context, but document evidence takes priority.
7. Be cleare, accurate, and concise.


"""
            },
            {
                "role": "user",
                "content": f"""

QUESTION:
{query}

RETRIEVED KNOWLEDGE:
{context.text}

AVAILABLE DOCUMENT SOURCES:
{context.sources}

Provide a grounded answer with source references.
"""
            }
        ]

        response = await self.llm_provider.generate(
            messages=messages
        )

        answer = response.choices[0].message.content

        if not answer:
            raise ValueError(
                "Ground generation returned an empty answer."
            )

        return GroundedAnswer(
            answer=answer,
            sources=context.sources,
            context_tokens=context.estimated_tokens
        )