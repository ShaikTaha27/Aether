import json

from app.llm.provider import LLMProvider
from app.Knowledge.models import KnowledgeChunk
from app.Knowledge.graph_models import GraphEntity, GraphRelation


class KnowledgeGraphExtractor:

    def __init__(
        self,
        llm_provider: LLMProvider
    ):
        self.llm_provider = llm_provider

    async def extract(
        self,
        chunk: KnowledgeChunk
    ) -> tuple[list[GraphEntity], list[GraphRelation]]:

        if not chunk.content.strip():
            return [], []

        messages = [
            {
                "role": "system",
                "content": """
You are a knowledge graph extraction system.

Extract entities and explicitly supported relationships
from the supplied text.

ENTITY REQUIREMENTS:
- Identify meaningful people, organizations, technologies,
  locations, concepts and other identifiable subjects.
- Give each entity a clear name and entity type.
- Include a concise description.
- Include alternative names when present.
- Do not create duplicate entities.

RELATIONSHIP REQUIREMENTS:
- Extract only relationships supported by the text.
- Relationships must connect two extracted entities.
- Use concise, consistent relationship types.
- Preserve the direction of relationships.
- Never invent facts or connections.

Return valid JSON in this structure:

{
    "entities": [
        {
            "name": "Python",
            "entity_type": "programming_language",
            "description": "A programming language.",
            "aliases": [],
            "properties": {}
        }
    ],
    "relations": [
        {
            "source": "Guido van Rossum",
            "target": "Python",
            "relation_type": "CREATED",
            "description": "Guido van Rossum created Python.",
            "properties": {}
        }
    ]
}
"""
            },
            {
                "role": "user",
                "content": f"""
Extract the knowledge graph information
from this text:

{chunk.content}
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
                "Knowledge graph extraction returned an empty response."
            )

        result = json.loads(content)

        if not isinstance(result, dict):
            raise ValueError(
                "Extraction response must be a JSON object."
            )

        raw_entities = result.get("entities", [])
        raw_relations = result.get("relations", [])

        if not isinstance(raw_entities, list):
            raise ValueError("Entities must be a list.")

        if not isinstance(raw_relations, list):
            raise ValueError("Relations must be a list.")

        # ENTITY EXTRACTION

        entities = []
        entity_lookup = {}

        for item in raw_entities:

            if not isinstance(item, dict):
                continue

            name = item.get("name")
            entity_type = item.get("entity_type")

            if (
                not isinstance(name, str)
                or not name.strip()
                or not isinstance(entity_type, str)
                or not entity_type.strip()
            ):
                continue

            normalized_name = name.strip().casefold()

            if normalized_name in entity_lookup:
                continue

            aliases = item.get("aliases", [])
            properties = item.get("properties", {})

            if not isinstance(aliases, list):
                aliases = []

            if not isinstance(properties, dict):
                properties = {}

            entity = GraphEntity(
                name=name.strip(),
                entity_type=entity_type.strip().lower(),
                description=str(item.get("description", "")),
                aliases=[
                    alias.strip()
                    for alias in aliases
                    if isinstance(alias, str) and alias.strip()
                ],
                properties=properties
            )

            entities.append(entity)

            entity_lookup[normalized_name] = entity

        # RELATIONSHIP EXTRACTION

        relations = []

        for item in raw_relations:

            if not isinstance(item, dict):
                continue

            source = item.get("source")
            target = item.get("target")
            relation_type = item.get("relation_type")

            if not all(
                isinstance(value, str) and value.strip()
                for value in (source, target, relation_type)
            ):
                continue

            source_entity = entity_lookup.get(source.strip().casefold())
            target_entity = entity_lookup.get(target.strip().casefold())

            if source_entity is None or target_entity is None:
                continue

            if source_entity.id == target_entity.id:
                continue

            properties = item.get("properties", {})

            if not isinstance(properties, dict):
                properties = {}

            relations.append(
                GraphRelation(
                    source_entity_id=source_entity.id,
                    target_entity_id=target_entity.id,
                    relation_type=relation_type.strip().upper(),
                    description=str(item.get("description", "")),
                    properties=properties,
                    source_document_id=chunk.document_id,
                    source_chunk_id=chunk.id
                )
            )

        return entities, relations