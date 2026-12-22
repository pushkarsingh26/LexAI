import json

import pytest
import httpx2
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.database import Database
from app.ingestion import store_corpus
from app.main import create_app
from app.models.knowledge import Answer, Chunk, Citation, ResearchThread
from app.services import knowledge
from app.services.auth import create_account
from app.services.llm import Generation, ProviderUnavailable, TextModel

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
        with client.app.state.database.sessions() as session:
            create_account(session, "tester", "test-password-123")
        token = client.post("/auth/login", json={"username": "tester", "password": "test-password-123"}).json()["token"]
        client.headers["Authorization"] = "Bearer " + token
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


@pytest.fixture
def research_client(tmp_path, corpus):
    with TestClient(create_app(Settings(database_path=tmp_path / "research.sqlite3"))) as client:
        store_corpus.import_corpus(client.app.state.database, *corpus)
        with client.app.state.database.sessions() as session:
            create_account(session, "tester", "test-password-123")
        token = client.post("/auth/login", json={"username": "tester", "password": "test-password-123"}).json()["token"]
        client.headers["Authorization"] = "Bearer " + token
        yield client


def model_output(provision_id=PROVISION_ID):
    return json.dumps({"status": "answered", "evidence_ids": [provision_id + "/full"]})


class MockModel:
    def __init__(self, *answers):
        self.answers = iter(answers)
        self.calls = []

    def generate(self, instructions, evidence):
        self.calls.append(json.loads(evidence))
        output = next(self.answers)
        if isinstance(output, Exception):
            raise output
        return Generation(output, "mock", "mock-model")

    def close(self):
        pass


def test_research_repairs_once_and_persists_verified_answer(research_client):
    model = MockModel(model_output("sample-act:section:999"), model_output())
    app = research_client.app
    app.state.text_model.close()
    app.state.text_model = model
    response = research_client.post("/research", json={"question": "What does section 66C provide?"})
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "answered" and result["model"] == "mock-model"
    assert result["citations"][0]["source_sha256"] == DIGEST
    assert result["citations"][0]["excerpt"] == TEXT
    assert result["citations"][0]["document_title"] == "Sample Act"
    assert result["citations"][0]["provision_number"] == "66C"
    assert result["citations"][0]["source_url"] == "https://example.gov.in/act.pdf"
    assert result["citations"][0]["page_start"] == result["citations"][0]["page_end"] == 3
    assert research_client.get(f"/sections/{PROVISION_ID}").status_code == 200
    assert len(model.calls) == 2
    assert [item["evidence_id"] for item in model.calls[0]["evidence"]] == [PROVISION_ID + "/full"]
    with app.state.database.sessions() as session:
        row = session.get(Answer, result["answer_id"])
        citation = session.query(Citation).filter_by(answer_id=row.id).one()
        assert row.text == result["answer"] and row.question == "What does section 66C provide?"
        assert citation.section_id == PROVISION_ID and citation.excerpt == TEXT
        assert session.get(ResearchThread, row.thread_id) is not None


@pytest.mark.parametrize("bad_answer", [
    model_output("sample-act:section:999"),
    model_output(SECOND_ID),
    json.dumps({"status": "answered", "evidence_ids": [], "answer": TEXT}),
    json.dumps({"status": "answered", "evidence_ids": []}),
    json.dumps({"status": "answered", "evidence_ids": [PROVISION_ID + "/full"] * 2}),
    json.dumps({"status": "unsupported", "evidence_ids": [PROVISION_ID + "/full"]}),
])
def test_research_rejects_unverifiable_response(research_client, bad_answer):
    model = MockModel(bad_answer, bad_answer)
    research_client.app.state.text_model.close()
    research_client.app.state.text_model = model
    response = research_client.post("/research", json={"question": "Explain section 66C"})
    assert response.status_code == 502 and len(model.calls) == 2
    with research_client.app.state.database.sessions() as session:
        assert session.query(Answer).count() == 0


def test_research_rejects_retrieved_but_irrelevant_id(research_client):
    model = MockModel(model_output(SECOND_ID), model_output(SECOND_ID))
    research_client.app.state.text_model.close()
    research_client.app.state.text_model = model
    response = research_client.post("/research", json={"question": "Explain section 66C Sample"})
    assert response.status_code == 502
    assert SECOND_ID + "/full" in {item["evidence_id"] for item in model.calls[0]["evidence"]}


def test_refusal_provider_error_and_empty_question(research_client):
    model = MockModel(ProviderUnavailable())
    research_client.app.state.text_model.close()
    research_client.app.state.text_model = model
    refused = research_client.post("/research", json={"question": "When is Canadian income tax due?"})
    assert refused.status_code == 200 and refused.json()["status"] == "unsupported"
    assert refused.json()["provider"] is None and not model.calls
    failure = research_client.post("/research", json={"question": "Explain section 66C"})
    assert failure.status_code == 503
    assert failure.json()["error"]["code"] == "service_unavailable"
    assert research_client.post("/research", json={"question": "   "}).status_code == 422


def test_gemini_rate_limit_uses_only_configured_free_fallback(tmp_path):
    hosts = []

    def respond(request):
        hosts.append(request.url.host)
        if request.url.host == "generativelanguage.googleapis.com":
            assert request.headers["x-goog-api-key"] == "test-google"
            return httpx2.Response(429)
        assert request.headers["authorization"] == "Bearer test-router"
        assert json.loads(request.content)["model"] == "openrouter/free"
        return httpx2.Response(200, json={"model": "example-free-model", "choices": [
            {"message": {"content": model_output()}},
        ]})

    configured = Settings(
        database_path=tmp_path / "fallback.sqlite3", _env_file=None, GEMINI_API_KEY="test-google", OPENROUTER_API_KEY="test-router",
        llm_provider="gemini", llm_model="", llm_base_url="",
        llm_fallback_providers="groq,openrouter", openrouter_model="openrouter/free",
        groq_model="test", GROQ_API_KEY="test-groq", llm_free_quota_providers="",
    )
    with httpx2.Client(transport=httpx2.MockTransport(respond)) as client:
        result = TextModel(configured, client).generate("system", "evidence")
    assert result.provider == "openrouter"
    assert hosts == ["generativelanguage.googleapis.com", "openrouter.ai"]


def test_explicit_gemini_dotenv_source_overrides_process_key(tmp_path, monkeypatch):
    config = tmp_path / ".env"
    config.write_text("GEMINI_API_KEY=fixture-file\n", encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-process")
    assert Settings(_env_file=config).gemini_api_key.get_secret_value() == "fixture-process"
    settings = Settings(_env_file=config, gemini_key_source="dotenv")
    assert settings.gemini_api_key.get_secret_value() == "fixture-file"


def test_authentication_failure_is_not_retried_by_the_same_client(tmp_path):
    hosts = []

    def respond(request):
        hosts.append(request.url.host)
        if request.url.host == "generativelanguage.googleapis.com":
            return httpx2.Response(401)
        return httpx2.Response(200, json={"choices": [{"message": {"content": model_output()}}]})

    settings = Settings(
        database_path=tmp_path / "auth-provider.sqlite3", _env_file=None, GEMINI_API_KEY="test-gemini", NVIDIA_API_KEY="test-nvidia",
        llm_provider="gemini", llm_model="gemini-4-hydrogen", llm_base_url="",
        llm_fallback_providers="nvidia", llm_free_quota_providers="nvidia", nvidia_model="test-nvidia",
    )
    with httpx2.Client(transport=httpx2.MockTransport(respond)) as client:
        model = TextModel(settings, client)
        for _ in range(2):
            assert model.generate("system", "evidence").provider == "nvidia"
    assert hosts == ["generativelanguage.googleapis.com", "integrate.api.nvidia.com", "integrate.api.nvidia.com"]


def test_provider_refusal_suggestions_are_not_answer_citations(research_client):
    model = MockModel(json.dumps({"status": "unsupported", "evidence_ids": []}))
    research_client.app.state.text_model.close()
    research_client.app.state.text_model = model
    response = research_client.post("/research", json={"question": "Explain section 66C"})
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "unsupported" and result["citations"] == []
    assert result["provider"] == "mock"
    assert result["suggestions"][0]["source_url"] == "https://example.gov.in/act.pdf"
    assert research_client.get(f"/sections/{PROVISION_ID}").status_code == 200
    with research_client.app.state.database.sessions() as session:
        assert session.query(Citation).count() == 0


def test_library_navigation_search_and_missing_records(research_client):
    client = research_client
    assert len(client.get("/documents").json()) == 1
    sections = client.get(f"/documents/{SOURCE_ID}/sections").json()
    assert {row["id"] for row in sections} == {PROVISION_ID, SECOND_ID}
    for query in ("Exact passage", "Sample", "66C", PROVISION_ID):
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        assert PROVISION_ID in {row["id"] for row in response.json()}
    assert client.get("/search", params={"q": "zzzzzzzzzz"}).json() == []
    assert client.get("/search", params={"q": " "}).status_code == 422
    assert client.get("/documents/missing/sections").status_code == 404
    assert client.get(f"/sections/{PROVISION_ID}").json()["text"] == TEXT


def test_threads_history_isolation_and_pins(research_client):
    client = research_client
    model = MockModel(model_output())
    client.app.state.text_model.close()
    client.app.state.text_model = model
    first = client.post("/threads", json={"title": "Matter A"})
    assert first.status_code == 201
    a = first.json()["id"]
    b = client.post("/threads", json={"title": "Matter B"}).json()["id"]
    assert client.patch(f"/threads/{a}", json={"title": "Renamed"}).json()["title"] == "Renamed"
    assert client.post("/threads", json={"title": "  "}).status_code == 422
    answer = client.post("/research", json={"question": "What does section 66C provide?", "thread_id": a})
    assert answer.status_code == 200
    refusal = client.post("/research", json={"question": "Canadian tax filing deadline", "thread_id": a})
    assert refusal.json()["status"] == "unsupported"
    history = client.get(f"/threads/{a}").json()["history"]
    assert len(history) == 2 and history[0]["citations"] == answer.json()["citations"]
    assert history[1]["status"] == "unsupported" and history[1]["citations"] == []
    assert client.get(f"/threads/{b}").json()["history"] == []
    assert len(model.calls) == 1
    url = f"/threads/{a}/pins/{PROVISION_ID}"
    assert client.put(url).status_code == 200
    assert client.put(url).status_code == 200
    assert [pin["id"] for pin in client.get(f"/threads/{a}").json()["pins"]] == [PROVISION_ID]
    assert client.get(f"/threads/{b}").json()["pins"] == []
    assert client.delete(url).status_code == 200
    assert client.delete(url).status_code == 200
    assert client.get(f"/threads/{a}").json()["pins"] == []
    assert client.get("/threads/999999").status_code == 404
    assert client.get("/threads/0").status_code == 422
    assert client.put(f"/threads/{a}/pins/malformed").status_code == 422
    assert client.put(f"/threads/{a}/pins/sample-act:section:999").status_code == 404
    assert client.post("/research", json={"question": "Section 66C", "thread_id": 999999}).status_code == 404


def test_printable_note_api_data(research_client):
    client = research_client
    model = MockModel(model_output())
    client.app.state.text_model.close()
    client.app.state.text_model = model
    matter = client.post("/threads", json={"title": "Printable matter"}).json()
    empty = client.post("/threads", json={"title": "Empty matter"}).json()
    answer = client.post("/research", json={"question": "Explain section 66C", "thread_id": matter["id"]}).json()
    refusal = client.post("/research", json={"question": "Canadian tax filing deadline", "thread_id": matter["id"]}).json()
    assert client.put(f"/threads/{matter['id']}/pins/{SECOND_ID}").status_code == 200
    saved = client.get(f"/threads/{matter['id']}").json()
    assert saved["title"] == matter["title"]
    assert [entry["answer"] for entry in saved["history"]] == [answer["answer"], refusal["answer"]]
    assert saved["history"][0]["question"] == "Explain section 66C"
    assert saved["history"][0]["citations"] == answer["citations"]
    assert saved["history"][1]["status"] == "unsupported"
    assert saved["history"][1]["citations"] == []
    assert [pin["id"] for pin in saved["pins"]] == [SECOND_ID]
    pin = client.get(f"/sections/{SECOND_ID}").json()
    assert pin["text"] == TEXT and pin["provenance"]["source_url"] == "https://example.gov.in/act.pdf"
    assert client.get(f"/threads/{empty['id']}").json() == {**empty, "history": [], "pins": []}
    assert len(model.calls) == 1
