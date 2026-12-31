from dataclasses import asdict, is_dataclass
from uuid import uuid4

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, Field
from app.agents.agent import Agent

router = APIRouter(prefix="/agents", tags=["Agents"])


class AgentCreateRequest(BaseModel):
    name: str
    role: str
    objective: str
    instructions: str

    skills: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
    approval_required_tools: list[str] = Field(default_factory=list)

    model: str = "gpt-4o-mini"


def serialize_agent(agent):
    if is_dataclass(agent):
        return asdict(agent)

    if hasattr(agent, "__dict__"):
        return {
            key: value
            for key, value in vars(agent).items()
            if not key.startswith("_")
        }

    return agent


@router.post("/execute")
async def execute_agent(payload: dict, request: Request):

    objective = payload.get("objective")

    if not isinstance(objective, str) or not objective.strip():
        raise HTTPException(
            status_code=400,
            detail="A valid objective is required."
        )

    orchestrator = request.app.state.orchestrator
    execution_store = request.app.state.execution_store

    execution_id = str(uuid4())

    execution_store.create(execution_id, {
        "objective": objective,
        "agent_id": payload.get("agent_id"),
        "execution_mode": payload.get("execution_mode", "single"),
        "status": "pending"
    })

    execution_store.update(execution_id, {"status": "running"})

    try:
        result = await orchestrator.execute(
            task=objective,
            agent_id=payload.get("agent_id"),
            metadata=payload.get("metadata"),
            execution_mode=payload.get("execution_mode", "single"),
            execution_id=execution_id
        )

        final_status = str(result.get("status", "FAILED")).upper()

        execution_store.update(execution_id, {
            "status": final_status.lower(),
            "result": result,
            "error": result.get("error")
        })

        return {
            "execution_id": execution_id,
            "status": final_status,
            "result": result
        }

    except ValueError as exc:
        execution_store.update(execution_id, {
            "status": "failed",
            "error": str(exc)
        })
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception as exc:
        execution_store.update(execution_id, {
            "status": "failed",
            "error": str(exc)
        })
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/")
async def list_agents(request: Request):

    agent_registry = request.app.state.agent_registry
    agents = agent_registry.list_agents()

    return {
        "agents": [serialize_agent(agent) for agent in agents],
        "total": len(agents)
    }

@router.post("/")
async def create_agent(
    payload: AgentCreateRequest,
    request: Request
):
    agent_registry = request.app.state.agent_registry

    agent = Agent(
        id=str(uuid4()),
        name=payload.name,
        role=payload.role,
        objective=payload.objective,
        instructions=payload.instructions,
        skills=payload.skills,
        tools=payload.tools,
        permissions=payload.permissions,
        approval_required_tools=payload.approval_required_tools,
        model=payload.model
    )

    try:
        agent_registry.register(agent)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    return {
        "message": "Agent registered successfully.",
        "agent": serialize_agent(agent)
    }

@router.put("/{agent_id}")
async def update_agent(
    agent_id: str,
    payload: AgentCreateRequest,
    request: Request
):
    agent_registry = request.app.state.agent_registry

    agent = agent_registry.get(agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found."
        )

    agent.name = payload.name
    agent.role = payload.role
    agent.objective = payload.objective
    agent.instructions = payload.instructions
    agent.skills = payload.skills
    agent.tools = payload.tools
    agent.permissions = payload.permissions
    agent.approval_required_tools = payload.approval_required_tools
    agent.model = payload.model

    return {
        "message": "Agent updated successfully.",
        "agent": serialize_agent(agent)
    }


@router.get("/{agent_id}")
async def get_agent(agent_id: str, request: Request):

    agent_registry = request.app.state.agent_registry
    agent = agent_registry.get(agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found."
        )

    return {
        "agent": serialize_agent(agent)
    }