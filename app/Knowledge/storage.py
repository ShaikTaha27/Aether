
import json
import sqlite3

from pathlib import Path

from app.Knowledge.models import (
    Document,
    DocumentStatus,
    KnowledgeChunk
)


class KnowledgeStore:

    def __init__(
        self,
        database_path: str = "data/atlas_knowledge.db"
    ):

        self.database_path = database_path

        Path(database_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.connection = sqlite3.connect(database_path)

        self.connection.row_factory = sqlite3.Row

        self.connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        self._initialize()

    # DATABASE INITIALIZATION

    def _initialize(self):

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                source TEXT NOT NULL,
                content_type TEXT NOT NULL,
                status TEXT NOT NULL,
                metadata TEXT NOT NULL,
                content_hash TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                error TEXT
            )
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_document_status
            ON documents(status)
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_document_hash
            ON documents(content_hash)
        """)

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS knowledge_chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                content TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                metadata TEXT NOT NULL,
                created_at TEXT NOT NULL,

                FOREIGN KEY(document_id)
                    REFERENCES documents(id)
                    ON DELETE CASCADE
            )
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunk_document
            ON knowledge_chunks(document_id)
        """)

        # FULL-TEXT SEARCH INDEX

        self.connection.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_chunks_fts
            USING fts5(
                content,
                document_id UNINDEXED,
                chunk_id UNINDEXED
            )
        """)

        # KEEP FTS INDEX SYNCHRONIZED

        self.connection.executescript("""
            CREATE TRIGGER IF NOT EXISTS chunks_ai
            AFTER INSERT ON knowledge_chunks
            BEGIN
                INSERT INTO knowledge_chunks_fts(
                    content, document_id, chunk_id
                )
                VALUES (
                    new.content, new.document_id, new.id
                );
            END;

            CREATE TRIGGER IF NOT EXISTS chunks_ad
            AFTER DELETE ON knowledge_chunks
            BEGIN
                DELETE FROM knowledge_chunks_fts
                WHERE chunk_id = old.id;
            END;

            CREATE TRIGGER IF NOT EXISTS chunks_au
            AFTER UPDATE ON knowledge_chunks
            BEGIN
                DELETE FROM knowledge_chunks_fts
                WHERE chunk_id = old.id;

                INSERT INTO knowledge_chunks_fts(
                    content, document_id, chunk_id
                )
                VALUES (
                    new.content, new.document_id, new.id
                );
            END;
        """)

        # INITIALIZE FTS FOR EXISTING CHUNKS

        self.connection.execute("""
            INSERT INTO knowledge_chunks_fts(
                content, document_id, chunk_id
            )
            SELECT
                c.content,
                c.document_id,
                c.id
            FROM knowledge_chunks AS c
            WHERE NOT EXISTS (
                SELECT 1
                FROM knowledge_chunks_fts AS f
                WHERE f.chunk_id = c.id
            )
        """)

        self.connection.commit()

    # DOCUMENT OPERATIONS

    def save_document(
        self,
        document: Document
    ) -> None:

        self.connection.execute("""
            INSERT INTO documents (
                id, name, source, content_type,
                status, metadata, content_hash,
                created_at, updated_at, error
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                source = excluded.source,
                content_type = excluded.content_type,
                status = excluded.status,
                metadata = excluded.metadata,
                content_hash = excluded.content_hash,
                updated_at = excluded.updated_at,
                error = excluded.error
        """, (
            document.id,
            document.name,
            document.source,
            document.content_type,
            document.status.value,
            json.dumps(document.metadata),
            document.content_hash,
            document.created_at.isoformat(),
            document.updated_at.isoformat(),
            document.error
        ))

        self.connection.commit()

    def get_document(
        self,
        document_id: str
    ) -> Document | None:

        row = self.connection.execute("""
            SELECT *
            FROM documents
            WHERE id = ?
        """, (document_id,)).fetchone()

        if not row:
            return None

        return self._deserialize_document(row)

    def list_documents(
        self,
        status: DocumentStatus | None = None,
        limit: int = 100
    ) -> list[Document]:

        query = "SELECT * FROM documents WHERE 1=1"
        parameters = []

        if status is not None:
            query += " AND status = ?"
            parameters.append(status.value)

        query += " ORDER BY created_at DESC LIMIT ?"
        parameters.append(limit)

        rows = self.connection.execute(
            query,
            parameters
        ).fetchall()

        return [
            self._deserialize_document(row)
            for row in rows
        ]

    def update_document_status(
        self,
        document_id: str,
        status: DocumentStatus,
        error: str | None = None
    ) -> None:

        from datetime import datetime, timezone

        self.connection.execute("""
            UPDATE documents
            SET status = ?,
                error = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            status.value,
            error,
            datetime.now(timezone.utc).isoformat(),
            document_id
        ))

        self.connection.commit()

    def delete_document(
        self,
        document_id: str
    ) -> bool:

        cursor = self.connection.execute("""
            DELETE FROM documents
            WHERE id = ?
        """, (document_id,))

        self.connection.commit()

        return cursor.rowcount > 0

    def find_by_hash(
        self,
        content_hash: str
    ) -> Document | None:

        row = self.connection.execute("""
            SELECT *
            FROM documents
            WHERE content_hash = ?
            LIMIT 1
        """, (content_hash,)).fetchone()

        if not row:
            return None

        return self._deserialize_document(row)

    # CHUNK OPERATIONS

    def save_chunks(
        self,
        chunks: list[KnowledgeChunk]
    ) -> None:

        self.connection.executemany("""
            INSERT INTO knowledge_chunks (
                id, document_id, content,
                chunk_index, metadata, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(id) DO UPDATE SET
                document_id = excluded.document_id,
                content = excluded.content,
                chunk_index = excluded.chunk_index,
                metadata = excluded.metadata
        """, [
            (
                chunk.id,
                chunk.document_id,
                chunk.content,
                chunk.chunk_index,
                json.dumps(chunk.metadata),
                chunk.created_at.isoformat()
            )
            for chunk in chunks
        ])

        self.connection.commit()

    def get_chunks(
        self,
        document_id: str
    ) -> list[KnowledgeChunk]:

        rows = self.connection.execute("""
            SELECT *
            FROM knowledge_chunks
            WHERE document_id = ?
            ORDER BY chunk_index ASC
        """, (document_id,)).fetchall()

        return [
            self._deserialize_chunk(row)
            for row in rows
        ]

    def delete_chunks(
        self,
        document_id: str
    ) -> None:

        self.connection.execute("""
            DELETE FROM knowledge_chunks
            WHERE document_id = ?
        """, (document_id,))

        self.connection.commit()

    # KEYWORD RETRIEVAL

    def search_chunks(
        self,
        query: str,
        limit: int = 10
    ) -> list[KnowledgeChunk]:

        terms = query.split()

        if not terms:
            return []

        match_query = " OR ".join(
            f'"{term.replace(chr(34), "")}"'
            for term in terms
            if term.replace('"', '')
        )

        if not match_query:
            return []

        rows = self.connection.execute("""
            SELECT c.*
            FROM knowledge_chunks_fts AS f
            JOIN knowledge_chunks AS c
                ON c.id = f.chunk_id
            WHERE knowledge_chunks_fts MATCH ?
            ORDER BY bm25(knowledge_chunks_fts)
            LIMIT ?
        """, (match_query, limit)).fetchall()

        return [
            self._deserialize_chunk(row)
            for row in rows
        ]

    # DESERIALIZATION

    def _deserialize_document(
        self,
        row: sqlite3.Row
    ) -> Document:

        from datetime import datetime

        return Document(
            id=row["id"],
            name=row["name"],
            source=row["source"],
            content_type=row["content_type"],
            status=DocumentStatus(row["status"]),
            metadata=json.loads(row["metadata"]),
            content_hash=row["content_hash"],
            created_at=datetime.fromisoformat(
                row["created_at"]
            ),
            updated_at=datetime.fromisoformat(
                row["updated_at"]
            ),
            error=row["error"]
        )

    def _deserialize_chunk(
        self,
        row: sqlite3.Row
    ) -> KnowledgeChunk:

        from datetime import datetime

        return KnowledgeChunk(
            id=row["id"],
            document_id=row["document_id"],
            content=row["content"],
            chunk_index=row["chunk_index"],
            metadata=json.loads(row["metadata"]),
            created_at=datetime.fromisoformat(
                row["created_at"]
            )
        )

    # CONNECTION MANAGEMENT

    def close(self) -> None:

        self.connection.close()
