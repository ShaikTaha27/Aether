from app.Knowledge.models import KnowledgeChunk
from app.Knowledge.graph_extraction import KnowledgeGraphExtractor
from app.Knowledge.graph_storage import KnowledgeGraphStore
from app.Knowledge.graph_mentions import GraphMentionStore


class KnowledgeGraphIngestion:

    def __init__(
        self,
        extractor: KnowledgeGraphExtractor,
        graph_store: KnowledgeGraphStore,
        mention_store: GraphMentionStore
    ):
        self.extractor = extractor
        self.graph_store = graph_store
        self.mention_store = mention_store

    async def process_chunk(
        self,
        chunk: KnowledgeChunk
    ) -> dict:

        entities, relations = await self.extractor.extract(chunk)

        if not entities:
            return {
                "chunk_id": chunk.id,
                "entities_extracted": 0,
                "relations_extracted": 0,
                "entities_stored": 0,
                "relations_stored": 0,
                "mentions_created": 0
            }

        storage_result = self.graph_store.save_graph(
            entities=entities,
            relations=relations
        )

        mentions_created = self.mention_store.link_entities(
            chunk=chunk,
            entities=entities
        )

        return {
            "chunk_id": chunk.id,
            "entities_extracted": len(entities),
            "relations_extracted": len(relations),
            "entities_stored": storage_result["entities"],
            "relations_stored": storage_result["relations"],
            "mentions_created": mentions_created
        }