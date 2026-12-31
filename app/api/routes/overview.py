from fastapi import APIRouter, Request

router = APIRouter(prefix="/overview", tags=["Overview"])


@router.get("/")
async def get_overview(request: Request):
    execution_store = request.app.state.execution_store
    executions = execution_store.list(limit=500)

    total = len(executions)

    completed = sum(
        1 for item in executions
        if str(item.get("status", "")).lower() == "completed"
    )

    running = sum(
        1 for item in executions
        if str(item.get("status", "")).lower() == "running"
    )

    failed = sum(
        1 for item in executions
        if str(item.get("status", "")).lower() == "failed"
    )

    return {
        "stats": {
            "total_executions": total,
            "completed_executions": completed,
            "running_executions": running,
            "failed_executions": failed,
        },
        "recent_executions": executions[:10],
    }