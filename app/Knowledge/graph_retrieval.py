from dataclasses import dataclass

from app.Knowledge.retrieval_pipeline import KnowledgeRetrievalPipeline
from app.Knowledge.graph_query import KnowledgeGraphQuery
from app.Knowledge.graph_mentions import GraphMentionStore


@dataclass
class GraphRetrievalResult:
    chunks: list
    graph_context: list[dict]


class GraphRetriever:

    def __init__(
        self,
        retrieval_pipeline: KnowledgeRetrievalPipeline,
        graph_query: KnowledgeGraphQuery,
        mention_store: GraphMentionStore
    ):
        self.retrieval_pipeline = retrieval_pipeline
        self.graph_query = graph_query
        self.mention_store = mention_store

    async def retrieve(
        self,
        query: str,
        limit: int = 5,
        candidate_limit: int = 20,
        graph_depth: int = 2,
        graph_node_limit: int = 50
    ) -> GraphRetrievalResult:

        chunks = await self.retrieval_pipeline.retrieve(
            query=query,
            limit=limit,
            candidate_limit=candidate_limit
        )

        graph_context = []
        visited_entities = set()
        visited_relations = set()

        for chunk in chunks:

            entities = self.mention_store.get_chunk_entities(
                chunk.chunk_id
            )

            for entity in entities:

                entity_id = entity["id"]

                if entity_id in visited_entities:
                    continue

                graph = self.graph_query.traverse(
                    start_entity_id=entity_id,
                    max_depth=graph_depth,
                    max_nodes=graph_node_limit
                )

                visited_entities.update(
                    item["id"] for item in graph["entities"]
                )

                new_relations = [
                    relation
                    for relation in graph["relations"]
                    if relation["id"] not in visited_relations
                ]

                visited_relations.update(
                    relation["id"] for relation in new_relations
                )

                if graph["entities"]:
                    graph_context.append({
                        "seed_entity": entity,
                        "entities": graph["entities"],
                        "relations": new_relations
                    })

        return GraphRetrievalResult(
            chunks=chunks,
            graph_context=graph_context
        )