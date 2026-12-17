from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.knowledge import DocumentRead, SectionRead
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
