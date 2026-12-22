from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.knowledge import DocumentRead, SectionRead, SectionSummary
from app.services import knowledge

router = APIRouter()
DatabaseSession = Annotated[Session, Depends(get_session)]
ProvisionID = Annotated[
    str, Path(max_length=150, pattern=r"^[a-z0-9-]+:(section|rule|schedule|appendix):[0-9]+[A-Z]*$")
]


@router.get("/documents", response_model=list[DocumentRead])
def documents(session: DatabaseSession):
    return knowledge.list_documents(session)


@router.get("/sections/{identifier}", response_model=SectionRead)
def exact_section(identifier: ProvisionID, session: DatabaseSession):
    section = knowledge.get_section(session, identifier)
    if section is None:
        raise HTTPException(404, "Provision not found")
    return section


@router.get("/documents/{document_id}/sections", response_model=list[SectionSummary])
def document_sections(
    document_id: Annotated[str, Path(max_length=100, pattern=r"^[a-z0-9-]+$")],
    session: DatabaseSession,
):
    if knowledge.get_document(session, document_id) is None:
        raise HTTPException(404, "Document not found")
    return [knowledge.summarize(row) for row in knowledge.list_sections(session, document_id)]


@router.get("/search", response_model=list[SectionSummary])
def search(q: Annotated[str, Query(min_length=1, max_length=1200)], session: DatabaseSession):
    if not q.strip():
        raise HTTPException(422, "Search query must not be blank")
    return [knowledge.summarize(row) for row in knowledge.search_sections(session, q.strip())]
