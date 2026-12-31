from dataclasses import dataclass

from app.Knowledge.graph_retrieval import GraphRetrievalResult


@dataclass
class AssembledContext:
    text: str
    sources: list[dict]
    graph_entities: list[dict]
    graph_relations: list[dict]
    estimated_tokens: int


class KnowledgeContextAssembler:

    def __init__(
        self,
        max_tokens: int = 6000
    ):
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive.")

        self.max_tokens = max_tokens

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        # Conservative approximation, not exact model tokenization.
        return max(1, len(text) // 4)

    def assemble(
        self,
        retrieval: GraphRetrievalResult
    ) -> AssembledContext:

        sections = []
        sources = []
        graph_entities = {}
        graph_relations = {}

        used_tokens = 0

        sections.append("DOCUMENT EVIDENCE")

        for chunk in retrieval.chunks:

            if any(
                source["chunk_id"] == chunk.chunk_id
                for source in sources
            ):
                continue

            section = (
                f"\nSource document: {chunk.document_id}"
                f"\nChunk ID: {chunk.chunk_id}"
                f"\nEvidence:\n{chunk.content}\n"
            )

            token_count = self._estimate_tokens(section)

            if used_tokens + token_count > self.max_tokens:
                continue

            sections.append(section)
            used_tokens += token_count

            sources.append({
                "document_id": chunk.document_id,
                "chunk_id": chunk.chunk_id,
                "score": chunk.score
            })

        sections.append("\nKNOWLEDGE GRAPH")

        for graph in retrieval.graph_context:

            for entity in graph["entities"]:
                graph_entities[entity["id"]] = entity

            for relation in graph["relations"]:
                graph_relations[relation["id"]] = relation

        entity_lines = []

        for entity in graph_entities.values():
            entity_lines.append(
                f"- {entity['name']} "
                f"({entity['entity_type']}): "
                f"{entity['description']}"
            )

        relation_lines = []

        for relation in graph_relations.values():
            relation_lines.append(
                f"- {relation['source_entity_id']} "
                f"--[{relation['relation_type']}]--> "
                f"{relation['target_entity_id']}: "
                f"{relation['description']}"
            )

        graph_text = "\n".join(
            entity_lines + relation_lines
        )

        graph_tokens = self._estimate_tokens(graph_text)

        if used_tokens + graph_tokens <= self.max_tokens:
            sections.append(graph_text)
            used_tokens += graph_tokens

        return AssembledContext(
            text="\n".join(sections),
            sources=sources,
            graph_entities=list(graph_entities.values()),
            graph_relations=list(graph_relations.values()),
            estimated_tokens=used_tokens
        )