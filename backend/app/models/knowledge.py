from datetime import datetime

from sqlalchemy import (
    JSON, LargeBinary, CheckConstraint, ForeignKey, ForeignKeyConstraint, Text, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Created:
    created_at: Mapped[datetime] = mapped_column(server_default=func.current_timestamp())


class Document(Created, Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    version: Mapped[str]
    sha256: Mapped[str]
    source_url: Mapped[str]
    download_url: Mapped[str]
    legal_status: Mapped[str]
    verification_status: Mapped[str]
    source_metadata: Mapped[dict] = mapped_column(JSON)


class Section(Created, Base):
    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("document_id", "provision_type", "provision_number"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    provision_type: Mapped[str]
    provision_number: Mapped[str]
    heading: Mapped[str]
    text: Mapped[str] = mapped_column(Text)
    page_start: Mapped[int | None]
    page_end: Mapped[int | None]
    provenance: Mapped[dict] = mapped_column(JSON)


class Chunk(Created, Base):
    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("section_id", "id"),
        CheckConstraint("text_start >= 0 AND text_end > text_start"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    section_id: Mapped[str] = mapped_column(ForeignKey("sections.id"))
    kind: Mapped[str]
    text: Mapped[str] = mapped_column(Text)
    text_start: Mapped[int]
    text_end: Mapped[int]
    page_start: Mapped[int | None]
    page_end: Mapped[int | None]
    component: Mapped[dict | None] = mapped_column(JSON)


class ResearchThread(Created, Base):
    __tablename__ = "research_threads"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))


class Answer(Created, Base):
    __tablename__ = "answers"

    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[int] = mapped_column(ForeignKey("research_threads.id"), index=True)
    question: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    # Nullable payload preserves compatibility with answers saved before threads.
    details: Mapped[dict | None] = mapped_column(JSON)


class ProvisionPin(Created, Base):
    __tablename__ = "provision_pins"

    thread_id: Mapped[int] = mapped_column(ForeignKey("research_threads.id"), primary_key=True)
    section_id: Mapped[str] = mapped_column(ForeignKey("sections.id"), primary_key=True)


class Citation(Created, Base):
    __tablename__ = "citations"
    __table_args__ = (
        UniqueConstraint("answer_id", "position"),
        ForeignKeyConstraint(["section_id", "chunk_id"], ["chunks.section_id", "chunks.id"]),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    answer_id: Mapped[int] = mapped_column(ForeignKey("answers.id"))
    section_id: Mapped[str] = mapped_column(ForeignKey("sections.id"), index=True)
    chunk_id: Mapped[str | None]
    position: Mapped[int]
    page_start: Mapped[int | None]
    page_end: Mapped[int | None]
    excerpt: Mapped[str | None] = mapped_column(Text)


class UploadedSource(Base):
    __tablename__ = "uploaded_sources"

    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), primary_key=True)
    filename: Mapped[str]
    media_type: Mapped[str]
    content: Mapped[bytes] = mapped_column(LargeBinary)


class UploadedEmbedding(Base):
    __tablename__ = "uploaded_embeddings"

    chunk_id: Mapped[str] = mapped_column(ForeignKey("chunks.id"), primary_key=True)
    vector: Mapped[bytes] = mapped_column(LargeBinary)
