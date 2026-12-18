"""Persist verified parser output without changing its content."""

import json
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.database import Database
from app.models.knowledge import Chunk, Document, Section
from app.retrieval.index import rebuild_fts


def preserve(session: Session, model, rows: list[dict]) -> int:
    existing = {
        row.id: row for row in session.scalars(select(model).where(model.id.in_([r["id"] for r in rows])))
    }
    for row in rows:
        previous = existing.get(row["id"])
        if previous is None:
            session.add(model(**row))
        elif any(getattr(previous, key) != value for key, value in row.items()):
            raise ValueError(f"Stored snapshot differs for {row['id']}")
    session.flush()
    return len(rows) - len(existing)


def check_unique(rows: list[dict]) -> None:
    ids = {row["id"] for row in rows}
    if len(ids) != len(rows):
        raise ValueError("Duplicate identifiers in corpus input")


def import_corpus(database: Database, registry: Path, provisions: Path) -> dict:
    sources = [
        source for source in json.loads(registry.read_text(encoding="utf-8"))["documents"]
        if source["corpus_role"] == "core"
    ]
    documents = [
        {**{key: source[key] for key in (
            "title", "version", "sha256", "source_url", "download_url",
            "legal_status", "verification_status",
        )}, "id": source["document_id"], "source_metadata": source}
        for source in sources
    ]
    check_unique(documents)
    source_by_id = {document["id"]: document for document in documents}
    sections, chunks = [], []
    section_keys = (
        "id", "document_id", "provision_type", "provision_number", "heading",
        "text", "page_start", "page_end",
    )
    with provisions.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            record = json.loads(line)
            identifier = record["id"]
            source = source_by_id.get(record["document_id"])
            if source is None or source["verification_status"] != "verified" or any(
                record[key] != source[field] for key, field in (
                    ("document_version", "version"), ("source_sha256", "sha256"),
                    ("source_url", "download_url"), ("legal_status", "legal_status"),
                    ("verification_status", "verification_status"), ("document_title", "title"),
                )
            ):
                raise ValueError(f"Unverified or inconsistent source for {identifier}")
            if identifier != f"{source['id']}:{record['provision_type']}:{record['provision_number']}":
                raise ValueError(f"Invalid provision identifier {identifier}")
            page_start, page_end = record["page_start"], record["page_end"]
            if not (1 <= page_start <= page_end <= source["source_metadata"]["page_count"]):
                raise ValueError(f"Invalid page references for {identifier}")
            if [item["page"] for item in record["source_fragments"]] != sorted({
                item["page"] for item in record["source_fragments"]
            }) or not record["source_fragments"] or (
                record["source_fragments"][0]["page"], record["source_fragments"][-1]["page"]
            ) != (page_start, page_end):
                raise ValueError(f"Invalid source fragments for {identifier}")
            sections.append({
                **{key: record[key] for key in section_keys},
                "provenance": {key: value for key, value in record.items() if key not in section_keys},
            })
            components = {component["id"]: component for component in record["components"]}
            original = record["text"]
            whole = {
                "id": f"{identifier}/full", "section_id": identifier, "kind": "provision",
                "text": original, "text_start": 0, "text_end": len(original),
                "page_start": page_start, "page_end": page_end, "component": None,
            }
            if not original.strip():
                raise ValueError(f"Empty provision {identifier}")
            chunks.append(whole)
            for component in record["components"]:
                start, end = component["text_start"], component["text_end"]
                parent = components.get(component["parent_id"])
                if not (
                    component["id"].startswith(f"{identifier}/")
                    and 0 <= start < end <= len(original)
                    and page_start <= component["page_start"] <= component["page_end"] <= page_end
                    and (component["parent_id"] == identifier or (
                        parent is not None and parent["text_start"] < start and end <= parent["text_end"]
                    ))
                ):
                    raise ValueError(f"Invalid component {component['id']}")
                chunks.append({
                    "id": component["id"], "section_id": identifier, "kind": component["type"],
                    "text": original[start:end], "text_start": start, "text_end": end,
                    "page_start": component["page_start"], "page_end": component["page_end"],
                    "component": component,
                })
    if not documents or {section["document_id"] for section in sections} != source_by_id.keys():
        raise ValueError("Every verified core document must have provisions")
    check_unique(sections)
    check_unique(chunks)
    with database.sessions.begin() as session:
        session.execute(text("BEGIN IMMEDIATE"))
        inserted = {
            "documents": preserve(session, Document, documents),
            "sections": preserve(session, Section, sections),
            "chunks": preserve(session, Chunk, chunks),
        }
        stored_sections = select(Section.id).where(Section.document_id.in_(source_by_id))
        if set(session.scalars(stored_sections)) != {section["id"] for section in sections}:
            raise ValueError("Stored provisions differ from the supplied snapshot")
        stored_chunks = select(Chunk.id).where(Chunk.section_id.in_(stored_sections))
        if set(session.scalars(stored_chunks)) != {chunk["id"] for chunk in chunks}:
            raise ValueError("Stored chunks differ from the supplied snapshot")
        rebuild_fts(session.connection())
    return {"documents": len(documents), "sections": len(sections), "chunks": len(chunks), "inserted": inserted}
