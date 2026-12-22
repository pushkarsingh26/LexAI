import hashlib

import pymupdf
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.core.config import PROJECT_ROOT, Settings
from app.main import create_app
from app.ingestion.store_corpus import import_corpus
from app.models.knowledge import Document, Section, UploadedEmbedding
from app.retrieval.hybrid import local_search
from app.retrieval.fts import retrieve_fts
from app.services.auth import create_account
from app.services.research import validate


def test_upload_transaction_and_retrieval(tmp_path, monkeypatch):
    path = tmp_path / "upload.sqlite3"
    index = PROJECT_ROOT / "data/processed/semantic.npz"
    original_index = hashlib.file_digest(index.open("rb"), "sha256").hexdigest()
    with TestClient(create_app(Settings(database_path=path)), raise_server_exceptions=False) as client:
        import_corpus(client.app.state.database, PROJECT_ROOT / "data/sources.json",
                      PROJECT_ROOT / "data/processed/provisions.jsonl")
        with client.app.state.database.sessions() as session:
            create_account(session, "upload-test", "test-password-123")
        token = client.post("/auth/login", json={"username":"upload-test", "password":"test-password-123"}).json()["token"]
        headers = {"Authorization":"Bearer " + token}
        html = b"<html><body><h2>1. Quartz protocol</h2><p>Quartz protocol requires a lavender register.</p><script>alert(1)</script></body></html>"
        def upload(name, body, media="text/html", auth=headers):
            return client.post("/documents/upload", params={"filename": name},
                               content=body, headers={**auth, "Content-Type":media})
        assert upload("fixture.html", html, auth={}).status_code == 401
        assert upload("wrong.exe", html).status_code == 422
        assert upload("wrong.pdf", html, "application/pdf").status_code == 422
        assert upload("empty.html", b"").status_code == 422
        assert upload("too-large.html", b"x"*(5*1024*1024+1)).status_code == 413
        assert upload("no-provisions.html", b"<html><p>no provisions</p></html>").status_code == 422
        response = upload("../../fixture.html", html)
        assert response.status_code == 201, response.text
        identifier = response.json()["document_id"]
        assert upload("duplicate.html", html).status_code == 409
        document = client.get("/documents", headers=headers).json()
        row = next(row for row in document if row["id"] == identifier)
        assert row["verification_status"] == "unverified"
        assert row["source_metadata"]["original_filename"] == "fixture.html"
        download = client.get(row["source_url"], headers=headers)
        assert download.content == html
        assert download.headers["content-type"] == "application/octet-stream"
        assert client.get(row["source_url"]).status_code == 401
        provision = client.get(f"/sections/{identifier}:section:1", headers=headers).json()
        assert "lavender register" in provision["text"] and "alert(1)" not in provision["text"]
        assert any(row["document_id"] == identifier for row in client.get("/search", params={"q":"quartz protocol"}, headers=headers).json())
        pdf = pymupdf.open()
        page = pdf.new_page()
        # The statutory parser requires a bold numbered PDF heading.
        page.insert_text((72, 100), "1. Atlas procedure. -", fontname="hebo")
        page.insert_text((72, 125), "Atlas procedure mandates a cobalt log.")
        result = upload("fixture.pdf", pdf.tobytes(), "application/pdf")
        pdf.close()
        assert result.status_code == 201, result.text
        with client.app.state.database.sessions() as session:
            assert session.scalar(select(Section).where(Section.id == result.json()["document_id"]+":section:1")).page_start == 1
            assert len(session.scalars(select(Section).join(Document).where(Document.verification_status == "verified")).all()) == 229
            assert session.scalar(select(UploadedEmbedding).limit(1)) is not None
            hits = local_search().search(session, "quartz protocol lavender register", 20)
            assert any(hit.section_id == identifier+":section:1" for hit in hits)
            evidence, supported = retrieve_fts(session, "quartz protocol lavender register", 4, 3200, semantic=local_search())
            item = next(item for item in evidence if item.section_id.startswith(identifier))
            assert supported
            import json
            _, citations = validate(session, json.dumps({"status":"answered","evidence_ids":[item.chunk_id]}),
                                    {item.chunk_id:item}, "quartz protocol lavender register")
            assert citations[0].excerpt in provision["text"]
            assert citations[0].source_url == row["source_url"]
            assert citations[0].legal_status == "user-uploaded"
            assert session.execute(text("PRAGMA integrity_check")).scalar() == "ok"
            assert session.execute(text("PRAGMA foreign_key_check")).all() == []
        from app.ingestion import upload as upload_module
        def fail(*args):
            raise RuntimeError("forced failure after inserts")
        monkeypatch.setattr(upload_module, "index_document", fail)
        bad = html.replace(b"Quartz", b"Amber").replace(b"quartz", b"amber")
        assert upload("failure.html", bad).status_code == 500
        with client.app.state.database.sessions() as session:
            assert not session.scalar(select(Document).where(Document.sha256 == hashlib.sha256(bad).hexdigest()))
    assert hashlib.file_digest(index.open("rb"), "sha256").hexdigest() == original_index
