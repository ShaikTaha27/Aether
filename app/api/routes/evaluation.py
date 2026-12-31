from dataclasses import asdict, is_dataclass
from enum import Enum

from fastapi import APIRouter, Request, HTTPException

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


def serialize_report(value):
    if is_dataclass(value):
        return {
            key: serialize_report(item)
            for key, item in asdict(value).items()
        }

    if isinstance(value, dict):
        return {
            key: serialize_report(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [serialize_report(item) for item in value]

    if isinstance(value, Enum):
        return value.value

    if hasattr(value, "__dict__"):
        return {
            key: serialize_report(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


@router.get("/")
async def get_evaluation(request: Request):
    execution_store = request.app.state.execution_store

    executions = execution_store.list(limit=500)

    evaluated = [
        execution for execution in executions
        if execution.get("result", {}).get("evaluation") is not None
    ]

    reports = [
        {
            "execution_id": execution.get("id"),
            "status": execution.get("status"),
            "evaluation": serialize_report(
                execution["result"]["evaluation"]
            )
        }
        for execution in evaluated
    ]

    return {
        "total_evaluated": len(reports),
        "reports": reports
    }


@router.get("/{execution_id}")
async def get_execution_evaluation(
    execution_id: str,
    request: Request
):
    execution_store = request.app.state.execution_store

    execution = execution_store.get(execution_id)

    if execution is None:
        raise HTTPException(
            status_code=404,
            detail="Execution not found"
        )

    result = execution.get("result", {})
    evaluation = result.get("evaluation")

    if evaluation is None:
        raise HTTPException(
            status_code=404,
            detail="Evaluation report not found"
        )

    return {
        "execution_id": execution_id,
        "evaluation": serialize_report(evaluation)
    }