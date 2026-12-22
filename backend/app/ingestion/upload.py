"""Parse and publish unverified user documents in one database transaction."""
import hashlib
import re
from pathlib import PurePosixPath

from sqlalchemy import select

from app.core.database import Database
from app.ingestion.legal_parser import parse_document
from app.ingestion.legal_sources import extract_html, extract_pdf
from app.ingestion.store_corpus import check_unique, preserve
from app.models.knowledge import Chunk, Document, Section, UploadedEmbedding, UploadedSource
from app.retrieval.index import index_document
from app.retrieval.semantic import MiniLM, normalize

MAX_BYTES = 5 * 1024 * 1024
MAX_CHUNKS = 1000
MEDIA_TYPES = {".pdf": "application/pdf", ".html": "text/html", ".htm": "text/html"}


class DuplicateUpload(ValueError):
    pass


def safe_filename(filename: str) -> str:
    name = PurePosixPath(filename.replace("\\", "/")).name
    name = re.sub(r"[^a-zA-Z0-9._ -]", "_", name).strip(" .")
    if not name or len(name) > 150 or PurePosixPath(name).suffix.lower() not in MEDIA_TYPES:
        raise ValueError("Expected a PDF or HTML filename (maximum 150 characters)")
    return name


def publish_upload(
    database: Database, encoder: MiniLM, filename: str, content: bytes,
    media_type: str, origin: str, user_id: int, document_type: str = "act",
) -> dict:
    filename = safe_filename(filename)
    extension = PurePosixPath(filename).suffix.lower()
    if media_type != MEDIA_TYPES[extension]:
        raise ValueError("Content type does not match the filename")
    if not content or len(content) > MAX_BYTES:
        raise ValueError("File must contain between 1 byte and 5 MiB")
    digest = hashlib.sha256(content).hexdigest()
    identifier = "upload-" + digest
    with database.sessions() as session:
        if session.scalar(select(Document.id).where(Document.sha256 == digest)):
            raise DuplicateUpload("A document with this content already exists")
    extracted = extract_pdf(content, max_pages=200) if extension == ".pdf" else extract_html(content)
    if sum(len(line.text) for line in extracted.lines) > 500_000:
        raise ValueError("Extracted document exceeds the text limit")
    url = f"{origin.rstrip('/')}/documents/{identifier}/source"
    source = {
        "document_id": identifier, "title": f"{filename} (unverified upload)",
        "version": "uploaded snapshot", "document_type": document_type,
        "sha256": digest, "source_url": url, "download_url": url,
        "legal_status": "user-uploaded", "verification_status": "unverified",
        "original_filename": filename, "media_type": media_type,
        "uploaded_by": user_id, "page_count": extracted.page_count,
    }
    records, report = parse_document(extracted, source)
    if not records or any(report[key] for key in (
        "duplicate_identifiers", "malformed_provisions", "invalid_page_references",
        "unexpected_identifiers",
    )):
        raise ValueError("Unable to parse valid, unique provisions from this document")
    sections, chunks = [], []
    keys = ("id", "document_id", "provision_type", "provision_number",
            "heading", "text", "page_start", "page_end")
    for record in records:
        sections.append({
            **{key: record[key] for key in keys},
            "provenance": {key: value for key, value in record.items() if key not in keys},
        })
        component_rows = [{
            "id": record["id"] + "/full", "type": "provision",
            "text_start": 0, "text_end": len(record["text"]),
            "page_start": record["page_start"], "page_end": record["page_end"],
        }, *record["components"]]
        for component in component_rows:
            start, end = component["text_start"], component["text_end"]
            if not 0 <= start < end <= len(record["text"]):
                raise ValueError("Invalid provision component")
            chunks.append({
                "id": component["id"], "section_id": record["id"],
                "kind": component["type"], "text": record["text"][start:end],
                "text_start": start, "text_end": end,
                "page_start": component["page_start"], "page_end": component["page_end"],
                "component": component if component["type"] != "provision" else None,
            })
    check_unique(sections)
    check_unique(chunks)
    if len(chunks) > MAX_CHUNKS:
        raise ValueError("Document exceeds the provision component limit")
    embeddings = []
    for start in range(0, len(chunks), 16):
        batch = chunks[start:start + 16]
        vectors = normalize(encoder.encode([chunk["text"] for chunk in batch]))
        if len(vectors) != len(batch):
            raise ValueError("Incomplete embeddings")
        embeddings.extend(
            UploadedEmbedding(chunk_id=chunk["id"], vector=vector.tobytes())
            for chunk, vector in zip(batch, vectors)
        )
    with database.sessions.begin() as session:
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        if session.scalar(select(Document.id).where(Document.sha256 == digest)):
            raise DuplicateUpload("A document with this content already exists")
        preserve(session, Document, [{
            **{key: source[key] for key in ("title", "version", "sha256", "source_url",
                "download_url", "legal_status", "verification_status")},
            "id": identifier, "source_metadata": source,
        }])
        preserve(session, Section, sections)
        preserve(session, Chunk, chunks)
        session.add(UploadedSource(document_id=identifier, filename=filename,
                                   media_type=media_type, content=content))
        session.add_all(embeddings)
        session.flush()
        index_document(session.connection(), identifier)
    return {"document_id": identifier, "provisions": len(sections), "chunks": len(chunks),
            "verification_status": "unverified"}
