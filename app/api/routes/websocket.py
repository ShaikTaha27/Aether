import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/executions")
async def execution_updates(websocket: WebSocket):
    await websocket.accept()

    execution_store = websocket.app.state.execution_store
    previous_snapshot = None

    try:
        while True:
            executions = execution_store.list(limit=100)

            snapshot = json.dumps(
                executions,
                default=str,
                sort_keys=True
            )

            if snapshot != previous_snapshot:
                await websocket.send_json({
                    "event": "execution_update",
                    "total": len(executions),
                    "executions": executions
                })

                previous_snapshot = snapshot

            await asyncio.sleep(1)

    except WebSocketDisconnect:
        pass