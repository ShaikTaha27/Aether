import json
from datetime import datetime, timezone

class ConflictStore:

    def __init__(self, connection):
        self.connection = connection

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS memory_conflicts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            new_memory_id TEXT NOT NULL,
            existing_memory_id TEXT NOT NULL,
            detection TEXT NOT NULL,
            resolution TEXT NOT NULL,
            created_at TEXT NOT NULL
            )
      """)

        self.connection.commit()

    def save(
        self,
        new_memory_id: str,
        existing_memory_id: str,
        detection: dict,
        resolution: dict
    ):

        self.connection.execute("""
            INSERT INTO memory_conflicts (
                new_memory_id,
                existing_memory_id,
                detection,
                resolution,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            new_memory_id,
            existing_memory_id,
            json.dumps(detection),
            json.dumps(resolution),
            datetime.now(timezone.utc).isoformat()
        ))

        self.connection.commit()

