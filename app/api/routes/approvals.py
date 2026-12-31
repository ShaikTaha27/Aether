from dataclasses import asdict
from fastapi import APIRouter, Request, HTTPException

router = APIRouter(prefix="/approvals", tags=["Approvals"])


@router.get("/")
async def list_approvals(request: Request):
    approval_manager = request.app.state.approval_manager

    requests = approval_manager.get_pending_requests()

    return {
        "total": len(requests),
        "approvals": [asdict(item) for item in requests]
    }


@router.post("/{request_id}/approve")
async def approve_request(request_id: str, request: Request):
    approval_manager = request.app.state.approval_manager

    if not approval_manager.approve(request_id):
        raise HTTPException(
            status_code=404,
            detail="Approval request not found or already resolved"
        )

    return {
        "request_id": request_id,
        "status": "approved"
    }


@router.post("/{request_id}/reject")
async def reject_request(request_id: str, request: Request):
    approval_manager = request.app.state.approval_manager

    if not approval_manager.reject(request_id):
        raise HTTPException(
            status_code=404,
            detail="Approval request not found or already resolved"
        )

    return {
        "request_id": request_id,
        "status": "rejected"
    }