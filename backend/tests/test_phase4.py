import time

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.main import create_app
from app.models.auth import LoginSession
from app.models.knowledge import ResearchThread
from app.services.auth import create_account
from app.services.evaluation import metrics


def test_auth_isolation_expiry_and_migration(tmp_path):
    with TestClient(create_app(Settings(database_path=tmp_path/"auth.sqlite3"))) as client:
        assert client.get("/documents").status_code == 401
        assert client.get("/evaluation").status_code == 401
        assert client.get("/usage").status_code == 401
        assert client.post("/research", json={"question":"test"}).status_code == 401
        with client.app.state.database.sessions() as session:
            session.add(ResearchThread(title="Legacy"))
            session.commit()
            create_account(session, "first", "test-password-123")
            create_account(session, "second", "test-password-456")
        assert client.post("/auth/login", json={"username":"first","password":"wrong"}).status_code == 401
        def login(name, password):
            token = client.post("/auth/login", json={"username":name,"password":password}).json()["token"]
            return {"Authorization": "Bearer "+token}
        first = login("first", "test-password-123")
        second = login("second", "test-password-456")
        legacy = client.get("/threads", headers=first).json()[0]["id"]
        assert client.get("/threads", headers=second).json() == []
        assert client.get(f"/threads/{legacy}", headers=second).status_code == 404
        assert client.post("/research", headers=second, json={"question":"test","thread_id":legacy}).status_code == 404
        assert client.post("/auth/logout", headers=first).status_code == 200
        assert client.get("/threads", headers=first).status_code == 401
        with client.app.state.database.sessions() as session:
            session.scalar(select(LoginSession)).expires = int(time.time())-1
            session.commit()
        assert client.get("/threads", headers=second).status_code == 401


def test_metrics_failures_in_denominator():
    rows = [
        {"expected_outcome":"answer","correct":True,"retrieval_hit":True,"status":"answered","latency_ms":100},
        {"expected_outcome":"answer","correct":False,"retrieval_hit":True,"status":"provider_failure","latency_ms":200},
        {"expected_outcome":"answer","correct":False,"retrieval_hit":True,"status":"unsupported","latency_ms":30},
        {"expected_outcome":"refusal","correct":True,"retrieval_hit":False,"status":"unsupported","latency_ms":10},
    ]
    result = metrics(rows)
    assert result["citation_accuracy"] == 1/34
    assert result["retrieval_accuracy"] == 3/34
    assert result["correct_refusal_rate"] == 1/6
    assert result["false_refusals"] == result["provider_failures"] == 1
def test_usage_logging_sanitized_and_endpoint_configuration(tmp_path):
    import json
    import httpx2
    from app.services.llm import TextModel, configured_providers

    settings = Settings(database_path=tmp_path/"usage.sqlite3", llm_provider="gemini",
                        llm_model="gemini-4-hydrogen", llm_base_url="https://generativelanguage.googleapis.com/v1beta",
                        GEMINI_API_KEY="test-secret", gemini_key_source="environment", llm_fallback_providers="")
    assert configured_providers(settings)[0].base_url == settings.llm_base_url
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json={
        "candidates":[{"content":{"parts":[{"text":"private response"}]}}],
        "usageMetadata":{"totalTokenCount":17}
    }))
    model = TextModel(settings, httpx2.Client(transport=transport))
    try:
        model.generate("private instruction", "private question")
        row = model.usage[-1]
        assert row["tokens"] == 17 and row["status"] == "success"
        raw = model.usage_path.read_text()
        assert "test-secret" not in raw and "private" not in raw
        assert json.loads(raw)["provider"] == "gemini"
    finally:
        model.close()
def test_evaluation_persists_failure_and_resumes(tmp_path, monkeypatch):
    import json
    from app.services import evaluation
    from app.services.llm import ProviderUnavailable

    dataset = [{"id":"A", "question":"question", "expected_outcome":"answer",
                "expected_provision_ids":["id"]}]
    (tmp_path/"questions.json").write_text(json.dumps(dataset))
    monkeypatch.setattr(evaluation, "DIRECTORY", tmp_path)
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        kwargs["retrieved_ids"].append("id")
        raise ProviderUnavailable()
    monkeypatch.setattr(evaluation, "run_research", fail)
    from app.core.database import Database
    db = Database(tmp_path/"eval.sqlite3")
    result = evaluation.evaluate(db, Settings(), object(), tmp_path)
    path = tmp_path/f"result-{result['id']}.json"
    assert result["rows"][0]["status"] == "provider_failure"
    assert result["rows"][0]["reason_code"] == "providers_exhausted"
    assert result["metrics"]["citation_accuracy"] == 0
    assert result["metrics"]["retrieval_accuracy"] == 1/34
    evaluation.evaluate(db, Settings(), object(), tmp_path, resume=path)
    assert len(calls) == 1
    db.engine.dispose()
