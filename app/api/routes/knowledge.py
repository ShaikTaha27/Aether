import os
import tempfile

from fastapi import APIRouter, Request, HTTPException, UploadFile, File

router = APIRouter(prefix="/knowledge", tags=["Knowledge"])


@router.get("/search")
async def search_knowledge(
    request: Request,
    query: str,
    limit: int = 5
):
    if not query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    if limit < 1 or limit > 50:
        raise HTTPException(status_code=400, detail="Limit must be between 1 and 50")

    knowledge_manager = request.app.state.knowledge_manager

    results = knowledge_manager.retrieve(
        query=query,
        limit=limit,
        candidate_limit=max(20, limit)
    )

    return {
        "query": query,
        "total": len(results),
        "results": [
            {
                "content": item.content,
                "metadata": getattr(item, "metadata", {})
            }
            for item in results
        ]
    }


@router.post("/ingest")
async def ingest_document(
    request: Request,
    file: UploadFile = File(...)
):
    allowed_extensions = {".pdf", ".docx", ".txt", ".md"}
    extension = os.path.splitext(file.filename or "")[1].lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type."
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=extension
        ) as temp_file:
            temp_path = temp_file.name
            content = await file.read()
            temp_file.write(content)

        orchestrator = request.app.state.knowledge_ingestion

        return await orchestrator.ingest(temp_path)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        await file.close()