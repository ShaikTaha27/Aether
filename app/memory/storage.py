import json
import sqlite3

from datetime import datetime, timezone
from pathlib import Path

from app.memory.models import MemoryRecord, MemoryType, MemoryScope



class MemoryStore:

    def __init__(self, database_path: str = "data/atlas_memory.db"):

        self.database_path = database_path

        Path(database_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.connection = sqlite3.connect(database_path)

        self.connection.row_factory = sqlite3.Row

        self._initialize()

    def _initialize(self):

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS memories(
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                memory_type TEXT NOT NULL,
                agent_id TEXT,
                source TEXT,
                task_id TEXT,
                importance REAL NOT NULL,
                confidence REAL NOT NULL,
                tags TEXT NOT NULL,
                metadata TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_accessed TEXT,
                access_count INTEGER NOT NULL,
                expires_at TEXT
            )
        """)

        columns = {
            row["name"]
            for row in self.connection.execute(
                "PRAGMA table_info(memories)"
            ).fetchall()
        }

        if "scope" not in columns:
            self.connection.execute("""
                ALTER TABLE memories
                ADD COLUMN scope TEXT NOT NULL DEFAULT 'private'
            """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_memory_agent
            ON memories(agent_id)
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_memory_type
            ON memories(memory_type)
        """)

        # Persistent vector storage
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS memory_embeddings(
                memory_id TEXT PRIMARY KEY,
                embedding TEXT NOT NULL,
                model TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(memory_id)
                    REFERENCES memories(id)
                    ON DELETE CASCADE
            )
        """)

        self.connection.commit()

    def save(self, memory: MemoryRecord) -> None:

        self.connection.execute("""
            INSERT OR REPLACE INTO memories (
                id, content, memory_type, scope, agent_id,
                source, task_id, importance, confidence,
                tags, metadata, created_at, last_accessed,
                access_count, expires_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            memory.id,
            memory.content,
            memory.memory_type.value,
            memory.scope.value,
            memory.agent_id,
            memory.source,
            memory.task_id,
            memory.importance,
            memory.confidence,
            json.dumps(memory.tags),
            json.dumps(memory.metadata),
            memory.created_at.isoformat(),
            memory.last_accessed.isoformat()
            if memory.last_accessed else None,
            memory.access_count,
            memory.expires_at.isoformat()
            if memory.expires_at else None
        ))

        self.connection.commit()

    def save_embedding(
        self,
        memory_id: str,
        embedding: list[float],
        model: str
    ) -> None:

        self.connection.execute("""
            INSERT OR REPLACE INTO memory_embeddings (
                memory_id, embedding, model, created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            memory_id,
            json.dumps(embedding),
            model,
            datetime.now(timezone.utc).isoformat()
        ))

        self.connection.commit()

    def get_embedding(self, memory_id: str):

        row = self.connection.execute("""
            SELECT embedding, model
            FROM memory_embeddings
            WHERE memory_id = ?
        """, (memory_id,)).fetchone()

        if not row:
            return None

        return {
            "embedding": json.loads(row["embedding"]),
            "model": row["model"]
        }

    def list_embeddings(self, limit: int = 1000):

        rows = self.connection.execute("""
            SELECT memory_id, embedding, model
            FROM memory_embeddings
            LIMIT ?
        """, (limit,)).fetchall()

        return [
            {
                "memory_id": row["memory_id"],
                "embedding": json.loads(row["embedding"]),
                "model": row["model"]
            }
            for row in rows
        ]

    def delete_embedding(self, memory_id: str) -> None:

        self.connection.execute("""
            DELETE FROM memory_embeddings
            WHERE memory_id = ?
        """, (memory_id,))

        self.connection.commit()

    def get(self, memory_id: str) -> MemoryRecord | None:

        row = self.connection.execute(
            "SELECT * FROM memories WHERE id = ?",
            (memory_id,)
        ).fetchone()

        if not row:
            return None

        return self._deserialize(row)

    def list(
        self,
        agent_id: str | None = None,
        memory_type: MemoryType | None = None,
        include_shared: bool = False,
        limit: int = 100
    ) -> list[MemoryRecord]:

        query = "SELECT * FROM memories WHERE 1=1"
        parameters = []

        if agent_id is not None:
            if include_shared:
                query += " AND (agent_id = ? OR scope = ?)"
                parameters.extend([agent_id, MemoryScope.SHARED.value])
            else:
                query += " AND agent_id = ?"
                parameters.append(agent_id)

        if memory_type is not None:
            query += " AND memory_type = ?"
            parameters.append(memory_type.value)

        query += " ORDER BY created_at DESC LIMIT ?"
        parameters.append(limit)

        rows = self.connection.execute(
            query,
            parameters
        ).fetchall()

        return [self._deserialize(row) for row in rows]

    def delete(self, memory_id: str) -> bool:

        cursor = self.connection.execute(
            "DELETE FROM memories WHERE id = ?",
            (memory_id,)
        )

        self.connection.commit()

        return cursor.rowcount > 0

    def update_access(self, memory_id: str) -> None:

        self.connection.execute("""
            UPDATE memories
            SET access_count = access_count + 1,
                last_accessed = ?
            WHERE id = ?
        """, (
            datetime.now(timezone.utc).isoformat(),
            memory_id
        ))

        self.connection.commit()

    def _deserialize(self, row: sqlite3.Row) -> MemoryRecord:

        return MemoryRecord(
            id=row["id"],
            content=row["content"],
            memory_type=MemoryType(row["memory_type"]),
            scope=MemoryScope(row["scope"]),
            agent_id=row["agent_id"],
            source=row["source"],
            task_id=row["task_id"],
            importance=row["importance"],
            confidence=row["confidence"],
            tags=json.loads(row["tags"]),
            metadata=json.loads(row["metadata"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            last_accessed=(
                datetime.fromisoformat(row["last_accessed"])
                if row["last_accessed"] else None
            ),
            access_count=row["access_count"],
            expires_at=(
                datetime.fromisoformat(row["expires_at"])
                if row["expires_at"] else None
            )
        )

    def close(self) -> None:

        self.connection.close()