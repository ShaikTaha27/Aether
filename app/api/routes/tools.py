from fastapi import APIRouter, Request, HTTPException

router = APIRouter(prefix="/tools", tags=["Tools"])


@router.get("/")
async def list_tools(request: Request):
    tool_registry = request.app.state.tool_registry
    tools = tool_registry.list_tools()

    return {
        "total": len(tools),
        "tools": [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters
            }
            for tool in tools
        ]
    }


@router.get("/{tool_name}")
async def get_tool(tool_name: str, request: Request):
    tool_registry = request.app.state.tool_registry
    tool = tool_registry.get(tool_name)

    if tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")

    return {
        "name": tool.name,
        "description": tool.description,
        "parameters": tool.parameters
    }