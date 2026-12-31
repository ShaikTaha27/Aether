import json

from app.memory.models import MemoryRecord
from app.memory.manager import MemoryManagement
from app.llm.provider import LLMProvider
from app.memory.conflict_storage import ConflictStore


class MemoryConflictDetector:

    def __init__(
        self,
        memory_manager: MemoryManagement,
        llm_provider: LLMProvider,
        similarity_threshold: float = 0.75
    ):
        self.memory_manager = memory_manager
        self.llm_provider = llm_provider
        self.similarity_threshold = similarity_threshold
        self.conflict_store = ConflictStore(
            memory_manager.store.connection
        )

    def find_candidates(
        self,
        memory: MemoryRecord
    ) -> list[MemoryRecord]:

        candidates = self.memory_manager.recall(
            query=memory.content,
            agent_id=memory.agent_id,
            limit=20
        )

        return [
            candidate
            for candidate in candidates
            if candidate.id != memory.id
        ]

    async def detect_conflict(
        self,
        new_memory: MemoryRecord,
        existing_memory: MemoryRecord
    ) -> dict:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a memory conflict detection system. "
                    "Determine whether two statements contain "
                    "genuinely contradictory information. "
                    "Similarity alone does not mean contradiction."
                )
            },
            {
                "role": "user",
                "content": f"""
Compare these two memories.

NEW MEMORY:
{new_memory.content}

EXISTING MEMORY:
{existing_memory.content}

Return JSON with:
- conflict: boolean
- reason: explanation
- confidence: number between 0 and 1
"""
            }
        ]

        response = await self.llm_provider.generate(
            messages=messages,
            response_format={"type": "json_object"}
        )

        result = json.loads(
            response.choices[0].message.content
        )

        return result


    async def recommend_resolution(
            self,
            new_memory: MemoryRecord,
            existing_memory: MemoryRecord
    ) -> dict:

        messages = [
            {
                "role": "system",
                "contnet": (
                    "You are a memory conflict resolution system."
                    "Evaluate confliction memories using their"
                    "timestamps, confidence, importance and sources."
                    "Never assume newer information is automatically correct."
                    "When uncertain, require human review."
                )
            },
            {
                "role": "user",
                "content": f"""
NEW MEMORY:
Content: {new_memory.content}
Created: {new_memory.create_at}
Source: {new_memory.source}
Confidence: {new_memory.confidence}
Importance: {new_memory.importance}

EXISTING MEMORY:
Content: {existing_memory.content}
Created: {existing_memory.created_at}
Source: {existing_memory.source}
Confidence: {existing_memory.confidence}
Importance: {existing_memory.importance}

Recommand one action:
retain_new, retain_existing, retain_both, require_review.

Return JSON:
{{
    "action": "decision",
    "reason": "explanation"
}}
"""
            }
        ]

        response = await self.llm_provider.generate(
            messages=messages,
            response_format={"type": "json_object"}
        )

        result = json.loads(
            response.choices[0].message.content
        )

        allowed_actions = {
            "retain_new",
            "retain_existing",
            "retain_both",
            "require review"
        }

        if result.get("action") not in allowed_actions:
            raise ValueError("Invalid conflict resolution action")

        return result


    async def analyze_memory(
            self,
            memory: MemoryRecord
    ) -> list[dict]:

        candidates = self.find_candidates(memory)

        conflicts = []

        for candidate in candidates:

            detection = await self.detect_conflict(
                new_memory = memory,
                existing_memory = candidate
            )

            if not detection.get("conflict", False):
                continue

            resolution = await self.recommend_resolution(
                new_memory=memory,
                existing_memory = candidate
            )

            self.conflict_store.save(
                new_memory_id=memory.id,
                existing_memory_id=candidate.id,
                detection=detection,
                resolution=resolution
            )

            conflicts.append({
                "new_memory_id": memory.id,
                "existing_memory_id": candidate.id,
                "detection": detection,
                "resolution": resolution
            })

        return conflicts