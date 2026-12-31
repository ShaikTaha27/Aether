from uuid import uuid4

from fastapi import APIRouter, Request, HTTPException

router = APIRouter(prefix="/executions", tags=["Executions"])


@router.get("/")
async def list_executions(request: Request, limit: int = 100):
    if limit < 1 or limit > 500:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 500"
        )

    execution_store = request.app.state.execution_store
    executions = execution_store.list(limit=limit)

    return {
        "executions": executions,
        "total": len(executions)
    }


@router.get("/{execution_id}")
async def get_execution(execution_id: str, request: Request):
    execution_store = request.app.state.execution_store
    execution = execution_store.get(execution_id)

    if execution is None:
        raise HTTPException(
            status_code=404,
            detail="Execution not found"
        )

    return execution


@router.post("/{execution_id}/retry")
async def retry_execution(execution_id: str, request: Request):
    execution_store = request.app.state.execution_store

    original = execution_store.get(execution_id)

    if original is None:
        raise HTTPException(
            status_code=404,
            detail="Execution not found"
        )

    objective = original.get("objective")

    if not objective:
        result = original.get("result", {})
        objective = result.get("task")

    if not objective:
        raise HTTPException(
            status_code=400,
            detail="Original execution objective not available"
        )

    new_execution_id = str(uuid4())

    execution_store.create(new_execution_id, {
        "objective": objective,
        "agent_id": original.get("agent_id"),
        "execution_mode": original.get("execution_mode", "single"),
        "status": "pending",
        "retry_of": execution_id
    })

    execution_store.update(new_execution_id, {
        "status": "running"
    })

    try:
        orchestrator = request.app.state.orchestrator

        result = await orchestrator.execute(
            task=objective,
            agent_id=original.get("agent_id"),
            metadata=original.get("metadata"),
            execution_mode=original.get("execution_mode", "single"),
            execution_id=new_execution_id
        )

        status = str(result.get("status", "FAILED")).lower()

        execution_store.update(new_execution_id, {
            "status": status,
            "result": result,
            "error": result.get("error")
        })

        return {
            "execution_id": new_execution_id,
            "retry_of": execution_id,
            "status": status,
            "result": result
        }

    except Exception as exc:
        execution_store.update(new_execution_id, {
            "status": "failed",
            "error": str(exc)
        })

        raise HTTPException(status_code=500, detail=str(exc))