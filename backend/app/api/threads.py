from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.knowledge import DatabaseSession, ProvisionID
from app.models.knowledge import ResearchThread, Section
from app.schemas.threads import ThreadDetail, ThreadName, ThreadRead
from app.services import threads
from app.services.auth import current_user

router = APIRouter(prefix="/threads")
ThreadID = Annotated[int, Path(gt=0, le=2**63 - 1)]


def require_thread(session: Session, thread_id: int, user_id: int) -> ResearchThread:
    thread = session.get(ResearchThread, thread_id)
    if thread is None or thread.user_id != user_id:
        raise HTTPException(404, "Research thread not found")
    return thread


@router.get("", response_model=list[ThreadRead])
def list_threads(session: DatabaseSession, user_id: int = Depends(current_user)):
    return list(session.scalars(select(ResearchThread).where(ResearchThread.user_id == user_id).order_by(ResearchThread.id.desc())))


@router.post("", response_model=ThreadRead, status_code=201)
def create_thread(body: ThreadName, session: DatabaseSession, user_id: int = Depends(current_user)):
    thread = ResearchThread(title=body.title, user_id=user_id)
    session.add(thread)
    session.commit()
    return thread


@router.patch("/{thread_id}", response_model=ThreadRead)
def rename_thread(thread_id: ThreadID, body: ThreadName, session: DatabaseSession, user_id: int = Depends(current_user)):
    thread = require_thread(session, thread_id, user_id)
    thread.title = body.title
    session.commit()
    return thread


@router.get("/{thread_id}", response_model=ThreadDetail)
def read_thread(thread_id: ThreadID, session: DatabaseSession, user_id: int = Depends(current_user)):
    thread = require_thread(session, thread_id, user_id)
    return ThreadDetail(id=thread.id, title=thread.title,
                        history=threads.history(session, thread_id), pins=threads.pins(session, thread_id))


def change_pin(session: Session, thread_id: int, identifier: str, pinned: bool, user_id: int) -> dict:
    require_thread(session, thread_id, user_id)
    if session.get(Section, identifier) is None:
        raise HTTPException(404, "Provision not found")
    threads.set_pin(session, thread_id, identifier, pinned)
    return {"pinned": pinned}


@router.put("/{thread_id}/pins/{identifier}")
def pin(thread_id: ThreadID, identifier: ProvisionID, session: DatabaseSession, user_id: int = Depends(current_user)):
    return change_pin(session, thread_id, identifier, True, user_id)


@router.delete("/{thread_id}/pins/{identifier}")
def unpin(thread_id: ThreadID, identifier: ProvisionID, session: DatabaseSession, user_id: int = Depends(current_user)):
    return change_pin(session, thread_id, identifier, False, user_id)
