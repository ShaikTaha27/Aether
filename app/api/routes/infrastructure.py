from fastapi import APIRouter, Request

router = APIRouter(prefix="/infrastructure", tags=["Infrastructure"])


@router.get("/")
async def get_infrastructure(request: Request):
    infrastructure = request.app.state.infrastructure
    monitor = infrastructure.monitor

    return {
        "summary": monitor.get_summary(),
        "providers": monitor.get_provider_metrics(),
    }