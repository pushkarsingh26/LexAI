from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.models.knowledge import Answer, Citation, Document, ProvisionPin, ResearchThread, Section
from app.schemas.research import VerifiedCitation
from app.services.knowledge import summarize
from app.services.research import REFUSAL


def history(session: Session, thread_id: int) -> list[dict]:
    answers = session.scalars(select(Answer).where(Answer.thread_id == thread_id).order_by(Answer.id))
    entries = []
    for answer in answers:
        citations = []
        rows = session.execute(
            select(Citation, Section, Document)
            .join(Section, Section.id == Citation.section_id)
            .join(Document, Document.id == Section.document_id)
            .where(Citation.answer_id == answer.id).order_by(Citation.position)
        )
        for citation, section, document in rows:
            if citation.excerpt is None:
                continue
            citations.append(VerifiedCitation(
                provision_id=section.id, document_title=document.title, document_version=document.version,
                provision_type=section.provision_type, provision_number=section.provision_number,
                heading=section.heading, page_start=citation.page_start, page_end=citation.page_end,
                source_url=document.download_url, source_sha256=document.sha256,
                legal_status=document.legal_status, provision_status=section.provenance.get("provision_status"),
                excerpt=citation.excerpt,
            ))
        entries.append({
            "answer_id": answer.id, "thread_id": thread_id, "question": answer.question,
            "answer": answer.text, "citations": citations,
            "status": "unsupported" if answer.text == REFUSAL else "answered",
            "suggestions": [], "latency_ms": 0,
            **(answer.details or {}),
        })
    return entries


def pins(session: Session, thread_id: int) -> list[dict]:
    rows = session.scalars(select(Section).join(ProvisionPin, ProvisionPin.section_id == Section.id)
                           .where(ProvisionPin.thread_id == thread_id).order_by(ProvisionPin.created_at, Section.id))
    return [summarize(row) for row in rows]


def set_pin(session: Session, thread_id: int, section_id: str, pinned: bool) -> None:
    if pinned:
        session.execute(insert(ProvisionPin).values(thread_id=thread_id, section_id=section_id)
                        .on_conflict_do_nothing())
    else:
        session.execute(delete(ProvisionPin).where(
            ProvisionPin.thread_id == thread_id, ProvisionPin.section_id == section_id))
    session.commit()
