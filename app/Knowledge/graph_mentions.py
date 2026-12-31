from app.Knowledge.graph_storage import KnowledgeGraphStore
from app.Knowledge.models import KnowledgeChunk
from app.Knowledge.graph_models import GraphEntity


class GraphMentionStore:

    def __init__(self, graph_store: KnowledgeGraphStore):
        self.graph_store = graph_store
        self.connection = graph_store.connection

        self._initialize_table()

    def _initialize_table(self):

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS graph_entity_mentions (
                entity_id TEXT NOT NULL,
                document_id TEXT NOT NULL,
                chunk_id TEXT NOT NULL,

                PRIMARY KEY(entity_id, chunk_id),

                FOREIGN KEY(entity_id)
                    REFERENCES graph_entities(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(document_id)
                    REFERENCES documents(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(chunk_id)
                    REFERENCES knowledge_chunks(id)
                    ON DELETE CASCADE
            )
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_graph_mentions_chunk
            ON graph_entity_mentions(chunk_id)
        """)

    def link_entities(
        self,
        chunk: KnowledgeChunk,
        entities: list[GraphEntity]
    ) -> int:

        linked = 0

        with self.connection:

            for entity in entities:

                matches = self.graph_store.find_entity(
                    name=entity.name,
                    entity_type=entity.entity_type
                )

                if not matches:
                    continue

                entity_id = matches[0]["id"]

                cursor = self.connection.execute(
                    """
                    INSERT OR IGNORE INTO graph_entity_mentions (
                        entity_id,
                        document_id,
                        chunk_id
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        entity_id,
                        chunk.document_id,
                        chunk.id
                    )
                )

                linked += cursor.rowcount

        return linked

    def get_chunk_entities(
        self,
        chunk_id: str
    ) -> list[dict]:

        rows = self.connection.execute(
            """
            SELECT e.*
            FROM graph_entity_mentions m
            JOIN graph_entities e
                ON e.id = m.entity_id
            WHERE m.chunk_id = ?
            """,
            (chunk_id,)
        ).fetchall()

        return [
            self.graph_store._deserialize_entity(row)
            for row in rows
        ]