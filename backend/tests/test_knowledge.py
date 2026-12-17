import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.database import Database
from app.ingestion import store_corpus
from app.main import create_app
from app.models.knowledge import Answer, Chunk, Citation, ResearchThread
from app.services import knowledge

SOURCE_ID = "sample-act"
PROVISION_ID = "sample-act:section:66C"
SECOND_ID = "sample-act:section:70B"
CHUNK_ID = f"{PROVISION_ID}/clause-a"
TEXT = "66C. Sample.\n(a) Exact passage."
DIGEST = "a" * 64


@pytest.fixture
def corpus(tmp_path):
    source = {
        "document_id": SOURCE_ID, "title": "Sample Act", "version": "Source edition",
        "sha256": DIGEST, "source_url": "https://example.gov.in/act",
        "download_url": "https://example.gov.in/act.pdf", "legal_status": "enacted_snapshot",
        "verification_status": "verified", "corpus_role": "core", "page_count": 5,
    }
    records = [{
        "id": provision, "document_id": SOURCE_ID, "document_title": source["title"],
        "document_version": source["version"], "provision_type": "section",
        "provision_number": provision.rsplit(":", 1)[-1], "heading": "Sample",
        "text": TEXT, "page_start": 3, "page_end": 3, "source_url": source["download_url"],
        "source_sha256": DIGEST, "legal_status": source["legal_status"],
        "verification_status": "verified", "source_fragments": [{"page": 3, "lines": []}],
        "components": [],
    } for provision in (PROVISION_ID, SECOND_ID)]
    records[0]["components"] = [{
        "id": CHUNK_ID, "parent_id": PROVISION_ID, "type": "clause", "label": "a",
        "text_start": TEXT.index("(a)"), "text_end": len(TEXT), "page_start": 3, "page_end": 3,
    }]
    registry = tmp_path / "sources.json"
    provisions = tmp_path / "provisions.jsonl"
    registry.write_text(json.dumps({"documents": [
        source, {**source, "document_id": "historical-amendment", "corpus_role": "historical"},
    ]}), encoding="utf-8")
    provisions.write_text("\n".join(map(json.dumps, records)), encoding="utf-8")
    return registry, provisions


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "knowledge.sqlite3")
    database.initialize_schema()
    yield database
    database.engine.dispose()


def test_ingestion_and_idempotency(database, corpus):
    first = store_corpus.import_corpus(database, *corpus)
    second = store_corpus.import_corpus(database, *corpus)
    assert first["inserted"] == {"documents": 1, "sections": 2, "chunks": 3}
    assert second["inserted"] == {"documents": 0, "sections": 0, "chunks": 0}
    with database.sessions() as session:
        assert [document.id for document in knowledge.list_documents(session)] == [SOURCE_ID]
        assert knowledge.get_document(session, SOURCE_ID).sha256 == DIGEST
        assert len(knowledge.list_sections(session, SOURCE_ID)) == 2
        section = knowledge.find_provision(session, SOURCE_ID, "section", "66C")
        assert section.id == PROVISION_ID and section.text == TEXT
        assert section.provenance["source_sha256"] == DIGEST
        assert [(chunk.id, chunk.text) for chunk in knowledge.list_chunks(session, PROVISION_ID)] == [
            (f"{PROVISION_ID}/full", TEXT), (CHUNK_ID, "(a) Exact passage."),
        ]
        assert session.execute(text("PRAGMA foreign_key_check")).all() == []


def test_ingestion_rolls_back_after_provisions_were_flushed(database, corpus, monkeypatch):
    preserve = store_corpus.preserve

    def fail_chunks(session, model, rows):
        if model is Chunk:
            assert knowledge.get_section(session, PROVISION_ID) is not None
            raise ValueError("simulated chunk failure")
        return preserve(session, model, rows)

    monkeypatch.setattr(store_corpus, "preserve", fail_chunks)
    with pytest.raises(ValueError, match="chunk failure"):
        store_corpus.import_corpus(database, *corpus)
    with database.sessions() as session:
        assert knowledge.list_documents(session) == []
        assert knowledge.get_section(session, PROVISION_ID) is None


def test_citation_rejects_chunk_from_another_provision(database, corpus):
    store_corpus.import_corpus(database, *corpus)
    with database.sessions.begin() as session:
        session.add(ResearchThread(id=1, title="Research"))
        session.flush()
        session.add(Answer(id=1, thread_id=1, question="Question", text="Answer"))
        session.flush()
        session.add(Citation(answer_id=1, position=1, section_id=PROVISION_ID, chunk_id=CHUNK_ID))
    with pytest.raises(IntegrityError), database.sessions.begin() as session:
        session.add(Citation(answer_id=1, position=2, section_id=SECOND_ID, chunk_id=CHUNK_ID))


def test_api_exact_lookup_and_source_metadata(tmp_path, corpus):
    path = tmp_path / "api.sqlite3"
    with TestClient(create_app(Settings(database_path=path))) as client:
        store_corpus.import_corpus(client.app.state.database, *corpus)
        docs = client.get("/documents")
        assert docs.status_code == 200
        assert docs.json()[0]["source_metadata"]["version"] == "Source edition"
        result = client.get(f"/sections/{PROVISION_ID}")
        assert result.status_code == 200
        assert result.json()["text"] == TEXT
        assert result.json()["page_start"] == 3
        assert result.json()["provenance"]["source_sha256"] == DIGEST
        assert client.get("/sections/sample-act:section:999").json() == {
            "error": {"code": "not_found", "message": "Provision not found"},
        }
        invalid = client.get("/sections/malformed")
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "validation_error"
