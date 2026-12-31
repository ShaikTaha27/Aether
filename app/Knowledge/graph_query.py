from collections import deque

from app.Knowledge.graph_storage import KnowledgeGraphStore


class KnowledgeGraphQuery:

    def __init__(self, graph_store: KnowledgeGraphStore):
        self.graph_store = graph_store

    def find_entity(
        self,
        name: str,
        entity_type: str | None = None
    ) -> list[dict]:

        return self.graph_store.find_entity(
            name=name,
            entity_type=entity_type
        )

    def get_neighbors(
        self,
        entity_id: str,
        direction: str = "both"
    ) -> list[dict]:

        relations = self.graph_store.get_relations(
            entity_id=entity_id,
            direction=direction
        )

        neighbors = []

        for relation in relations:

            if relation["source_entity_id"] == entity_id:
                neighbor_id = relation["target_entity_id"]
            else:
                neighbor_id = relation["source_entity_id"]

            entity = self.graph_store.get_entity(neighbor_id)

            if entity is None:
                continue

            neighbors.append({
                "entity": entity,
                "relation": relation
            })

        return neighbors

    def traverse(
        self,
        start_entity_id: str,
        max_depth: int = 2,
        direction: str = "both",
        max_nodes: int = 100
    ) -> dict:

        if max_depth < 0:
            raise ValueError("max_depth cannot be negative.")

        if max_nodes <= 0:
            raise ValueError("max_nodes must be positive.")

        if direction not in {"incoming", "outgoing", "both"}:
            raise ValueError("Invalid relationship direction.")

        start_entity = self.graph_store.get_entity(
            start_entity_id
        )

        if start_entity is None:
            raise ValueError("Starting entity does not exist.")

        visited = {start_entity_id}
        entities = [start_entity]
        relations = []

        queue = deque([(start_entity_id, 0)])

        while queue and len(entities) < max_nodes:

            current_id, depth = queue.popleft()

            if depth >= max_depth:
                continue

            connected = self.get_neighbors(
                entity_id=current_id,
                direction=direction
            )

            for item in connected:

                relation = item["relation"]
                neighbor = item["entity"]
                neighbor_id = neighbor["id"]

                if relation["id"] not in {
                    existing["id"] for existing in relations
                }:
                    relations.append(relation)

                if neighbor_id in visited:
                    continue

                if len(entities) >= max_nodes:
                    break

                visited.add(neighbor_id)
                entities.append(neighbor)

                queue.append((neighbor_id, depth + 1))

        return {
            "start_entity_id": start_entity_id,
            "entities": entities,
            "relations": relations,
            "entity_count": len(entities),
            "relation_count": len(relations)
        }