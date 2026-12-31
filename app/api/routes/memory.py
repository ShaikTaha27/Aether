from dataclasses import asdict, is_dataclass
from fastapi import APIRouter, Request, HTTPException

router = APIRouter(prefix="/memory", tags=["Memory"])


@router.get("/")
async def list_memories(
    request: Request,
    limit: int = 100
):
    if limit < 1 or limit > 500:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 500"
        )

    memory_manager = request.app.state.memory_manager

    memories = memory_manager.store.list(
        limit=limit
    )

    records = [
        asdict(memory) if is_dataclass(memory)
        else memory
        for memory in memories
    ]

    return {
        "total": len(records),
        "memories": records
    }