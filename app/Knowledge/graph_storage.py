import json

from app.Knowledge.models import KnowledgeChunk
from app.Knowledge.graph_models import GraphEntity, GraphRelation
from app.Knowledge.storage import KnowledgeStore


class KnowledgeGraphStore:

    def __init__(self, knowledge_store: KnowledgeStore):
        self.knowledge_store = knowledge_store
        self.connection = knowledge_store.connection

        self._initialize_tables()

    def _initialize_tables(self):

        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS graph_entities (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                description TEXT NOT NULL,
                aliases TEXT NOT NULL,
                properties TEXT NOT NULL,
                created_at TEXT NOT NULL,

                UNIQUE(normalized_name, entity_type)
            );

            CREATE INDEX IF NOT EXISTS idx_graph_entity_name
            ON graph_entities(normalized_name);

            CREATE INDEX IF NOT EXISTS idx_graph_entity_type
            ON graph_entities(entity_type);


            CREATE TABLE IF NOT EXISTS graph_relations (
                id TEXT PRIMARY KEY,
                source_entity_id TEXT NOT NULL,
                target_entity_id TEXT NOT NULL,
                relation_type TEXT NOT NULL,
                description TEXT NOT NULL,
                properties TEXT NOT NULL,
                source_document_id TEXT,
                source_chunk_id TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY(source_entity_id)
                    REFERENCES graph_entities(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(target_entity_id)
                    REFERENCES graph_entities(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(source_document_id)
                    REFERENCES documents(id)
                    ON DELETE SET NULL,

                FOREIGN KEY(source_chunk_id)
                    REFERENCES knowledge_chunks(id)
                    ON DELETE SET NULL,

                UNIQUE(
                    source_entity_id,
                    target_entity_id,
                    relation_type,
                    source_chunk_id
                )
            );

            CREATE INDEX IF NOT EXISTS idx_graph_relation_source
            ON graph_relations(source_entity_id);

            CREATE INDEX IF NOT EXISTS idx_graph_relation_target
            ON graph_relations(target_entity_id);

            CREATE INDEX IF NOT EXISTS idx_graph_relation_type
            ON graph_relations(relation_type);
        """)

    @staticmethod
    def _normalize_name(name: str) -> str:
        return " ".join(name.casefold().split())

    def _save_entity(self, entity: GraphEntity) -> str:

        normalized_name = self._normalize_name(entity.name)

        existing = self.connection.execute(
            """
            SELECT *
            FROM graph_entities
            WHERE normalized_name = ?
            AND entity_type = ?
            """,
            (normalized_name, entity.entity_type)
        ).fetchone()

        if existing:

            aliases = json.loads(existing["aliases"])
            properties = json.loads(existing["properties"])

            for alias in entity.aliases:
                if alias.casefold() not in {
                    item.casefold() for item in aliases
                }:
                    aliases.append(alias)

            properties.update(entity.properties)

            description = (
                existing["description"]
                or entity.description
            )

            self.connection.execute(
                """
                UPDATE graph_entities
                SET aliases = ?,
                    properties = ?,
                    description = ?
                WHERE id = ?
                """,
                (
                    json.dumps(aliases),
                    json.dumps(properties),
                    description,
                    existing["id"]
                )
            )

            return existing["id"]

        self.connection.execute(
            """
            INSERT INTO graph_entities (
                id,
                name,
                normalized_name,
                entity_type,
                description,
                aliases,
                properties,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entity.id,
                entity.name,
                normalized_name,
                entity.entity_type,
                entity.description,
                json.dumps(entity.aliases),
                json.dumps(entity.properties),
                entity.created_at.isoformat()
            )
        )

        return entity.id

    def save_graph(
        self,
        entities: list[GraphEntity],
        relations: list[GraphRelation]
    ) -> dict[str, int]:

        entity_id_map = {}

        with self.connection:

            for entity in entities:
                canonical_id = self._save_entity(entity)
                entity_id_map[entity.id] = canonical_id

            saved_relations = 0

            for relation in relations:

                source_id = entity_id_map.get(
                    relation.source_entity_id
                )

                target_id = entity_id_map.get(
                    relation.target_entity_id
                )

                if source_id is None or target_id is None:
                    raise ValueError(
                        "Relationship references an entity "
                        "that was not included in the extracted graph."
                    )

                if source_id == target_id:
                    continue

                cursor = self.connection.execute(
                    """
                    INSERT OR IGNORE INTO graph_relations (
                        id,
                        source_entity_id,
                        target_entity_id,
                        relation_type,
                        description,
                        properties,
                        source_document_id,
                        source_chunk_id,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        relation.id,
                        source_id,
                        target_id,
                        relation.relation_type,
                        relation.description,
                        json.dumps(relation.properties),
                        relation.source_document_id,
                        relation.source_chunk_id,
                        relation.created_at.isoformat()
                    )
                )

                saved_relations += cursor.rowcount

        return {
            "entities": len(entity_id_map),
            "relations": saved_relations
        }

    def get_entity(self, entity_id: str) -> dict | None:

        row = self.connection.execute(
            """
            SELECT *
            FROM graph_entities
            WHERE id = ?
            """,
            (entity_id,)
        ).fetchone()

        if row is None:
            return None

        return self._deserialize_entity(row)

    def find_entity(
        self,
        name: str,
        entity_type: str | None = None
    ) -> list[dict]:

        normalized_name = self._normalize_name(name)

        if entity_type:

            rows = self.connection.execute(
                """
                SELECT *
                FROM graph_entities
                WHERE normalized_name = ?
                AND entity_type = ?
                """,
                (normalized_name, entity_type.lower())
            ).fetchall()

        else:

            rows = self.connection.execute(
                """
                SELECT *
                FROM graph_entities
                WHERE normalized_name = ?
                """,
                (normalized_name,)
            ).fetchall()

        return [
            self._deserialize_entity(row)
            for row in rows
        ]

    def get_relations(
        self,
        entity_id: str,
        direction: str = "both"
    ) -> list[dict]:

        if direction not in {"incoming", "outgoing", "both"}:
            raise ValueError("Invalid relationship direction.")

        if direction == "incoming":

            condition = "target_entity_id = ?"

        elif direction == "outgoing":

            condition = "source_entity_id = ?"

        else:

            condition = (
                "source_entity_id = ? OR target_entity_id = ?"
            )

        parameters = (
            (entity_id,)
            if direction != "both"
            else (entity_id, entity_id)
        )

        rows = self.connection.execute(
            f"""
            SELECT *
            FROM graph_relations
            WHERE {condition}
            """,
            parameters
        ).fetchall()

        return [
            self._deserialize_relation(row)
            for row in rows
        ]

    @staticmethod
    def _deserialize_entity(row) -> dict:

        return {
            "id": row["id"],
            "name": row["name"],
            "entity_type": row["entity_type"],
            "description": row["description"],
            "aliases": json.loads(row["aliases"]),
            "properties": json.loads(row["properties"]),
            "created_at": row["created_at"]
        }

    @staticmethod
    def _deserialize_relation(row) -> dict:

        return {
            "id": row["id"],
            "source_entity_id": row["source_entity_id"],
            "target_entity_id": row["target_entity_id"],
            "relation_type": row["relation_type"],
            "description": row["description"],
            "properties": json.loads(row["properties"]),
            "source_document_id": row["source_document_id"],
            "source_chunk_id": row["source_chunk_id"],
            "created_at": row["created_at"]
        }