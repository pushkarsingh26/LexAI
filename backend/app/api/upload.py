"""Authenticated upload and original-source download endpoints."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool

from app.core.database import get_session
from app.ingestion.upload import DuplicateUpload, MAX_BYTES, publish_upload
from app.models.knowledge import UploadedSource
from app.retrieval.hybrid import local_search
from app.retrieval.semantic import SemanticUnavailable
from app.services.auth import current_user
from sqlalchemy.orm import Session

router = APIRouter()


@router.post("/documents/upload", status_code=201)
async def upload(
    request: Request,
    filename: Annotated[str, Query(min_length=1, max_length=300)],
    user_id: Annotated[int, Depends(current_user)],
    document_type: Literal["act", "rules"] = "act",
):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "File exceeds the 5 MiB upload limit")
        body.extend(chunk)
    try:
        return await run_in_threadpool(
            publish_upload, request.app.state.database, local_search().encoder,
            filename, bytes(body), request.headers.get("content-type", "").split(";")[0].lower(),
            str(request.base_url), user_id, document_type,
        )
    except DuplicateUpload as error:
        raise HTTPException(409, str(error)) from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except SemanticUnavailable as error:
        raise HTTPException(503, "Upload embedding unavailable; no document was stored") from error


@router.get("/documents/{document_id}/source")
def source(
    document_id: str, session: Annotated[Session, Depends(get_session)],
    user_id: Annotated[int, Depends(current_user)],
):
    document = session.get(UploadedSource, document_id)
    if document is None:
        raise HTTPException(404, "Uploaded source not found")
    return Response(document.content, media_type="application/octet-stream", headers={
        "Content-Disposition": f'attachment; filename="{document.filename}"',
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox; default-src 'none'",
    })
