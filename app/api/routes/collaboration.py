from uuid import uuid4
from dataclasses import asdict, is_dataclass

from fastapi import APIRouter, Request, HTTPException


router = APIRouter(
    prefix="/collaboration",
    tags=["Collaboration"]
)


def serialize(value):
    if is_dataclass(value):
        return {
            key: serialize(item)
            for key, item in asdict(value).items()
        }

    if isinstance(value, dict):
        return {
            key: serialize(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [serialize(item) for item in value]

    if hasattr(value, "__dict__"):
        return {
            key: serialize(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }

    return value


@router.get("/agents")
async def list_collaboration_agents(request: Request):
    agent_registry = request.app.state.agent_registry

    agents = agent_registry.list_agents()

    return {
        "total": len(agents),
        "agents": [serialize(agent) for agent in agents]
    }


@router.post("/execute")
async def execute_collaboration(
    payload: dict,
    request: Request
):
    objective = payload.get("objective")

    if not isinstance(objective, str) or not objective.strip():
        raise HTTPException(
            status_code=400,
            detail="A valid objective is required."
        )

    selected_agent_ids = payload.get("selected_agent_ids")

    if selected_agent_ids is not None:
        if (
            not isinstance(selected_agent_ids, list)
            or not all(
                isinstance(agent_id, str) and agent_id.strip()
                for agent_id in selected_agent_ids
            )
        ):
            raise HTTPException(
                status_code=400,
                detail="selected_agent_ids must be a list of valid agent IDs."
            )

        if not selected_agent_ids:
            raise HTTPException(
                status_code=400,
                detail="Select at least one agent."
            )

        if len(selected_agent_ids) != len(set(selected_agent_ids)):
            raise HTTPException(
                status_code=400,
                detail="Selected agent IDs must be unique."
            )

    collaboration_manager = request.app.state.collaboration_manager

    collaboration_id = payload.get("collaboration_id")

    if not collaboration_id:
        collaboration_id = str(uuid4())

    try:
        result = await collaboration_manager.run_autonomous_collaboration(
            collaboration_id=collaboration_id,
            objective=objective.strip(),
            selected_agent_ids=selected_agent_ids
        )

        return {
            "collaboration_id": collaboration_id,
            "status": "completed",
            "result": serialize(result)
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )


@router.get("/findings/{collaboration_id}")
async def get_shared_findings(
    collaboration_id: str,
    request: Request
):
    collaboration_manager = request.app.state.collaboration_manager

    findings = collaboration_manager.get_shared_findings(
        collaboration_id=collaboration_id
    )

    return {
        "collaboration_id": collaboration_id,
        "total": len(findings),
        "findings": serialize(findings)
    }