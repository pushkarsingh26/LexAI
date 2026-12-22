from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import Chunk, Document, Section


def list_documents(session: Session) -> list[Document]:
    return list(session.scalars(select(Document).order_by(Document.id)))


def get_document(session: Session, document_id: str) -> Document | None:
    return session.get(Document, document_id)


def list_sections(session: Session, document_id: str) -> list[Section]:
    query = select(Section).where(Section.document_id == document_id).order_by(
        Section.page_start, Section.id
    )
    return list(session.scalars(query))


def get_section(session: Session, identifier: str) -> Section | None:
    return session.get(Section, identifier)


def find_provision(
    session: Session, document_id: str, provision_type: str, number: str,
) -> Section | None:
    return session.scalars(select(Section).filter_by(
        document_id=document_id, provision_type=provision_type, provision_number=number,
    )).one_or_none()


def list_chunks(session: Session, section_id: str) -> list[Chunk]:
    query = select(Chunk).where(Chunk.section_id == section_id).order_by(
        Chunk.text_start, Chunk.text_end.desc(), Chunk.id
    )
    return list(session.scalars(query))


def summarize(section: Section) -> dict:
    return {
        **{key: getattr(section, key) for key in (
            "id", "document_id", "provision_type", "provision_number", "heading", "page_start", "page_end"
        )},
        **{key: section.provenance.get(key) for key in ("chapter_number", "chapter_heading", "part_number")},
    }


def search_sections(session: Session, query: str) -> list[Section]:
    import re

    from app.retrieval.fts import retrieve_fts

    if re.fullmatch(r"[a-z0-9-]+:(section|rule|schedule|appendix):[0-9]+[a-z]*", query, re.I):
        document, kind, number = query.split(":")
        row = get_section(session, f"{document.lower()}:{kind.lower()}:{number.upper()}")
        return [row] if row is not None else []
    # Reuse provision-level FTS ranking, independent of research answerability.
    hits, _ = retrieve_fts(session, query, 229, 3200)
    return [session.get(Section, item.section_id) for item in hits]
