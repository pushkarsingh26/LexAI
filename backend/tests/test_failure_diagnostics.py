import json
import logging
from dataclasses import replace

import httpx2
import pytest

from app.core.config import Settings
from app.ingestion.store_corpus import import_corpus
from app.retrieval.legal import retrieve
from app.services.llm import FailureReason, ProviderUnavailable, TextModel
from app.services.research import UnverifiedAnswer, run_research, validate
from test_knowledge import corpus, database, PROVISION_ID
from test_fts import real_database

PRIVATE_QUESTION = "Explain section 66C. private-marker"
PRIVATE_RESPONSE = "private-provider-payload"
SECRET = "private-test-api-key"


def settings_for(tmp_path, fallback=""):
    return Settings(
        _env_file=None, database_path=tmp_path / "diagnostics.sqlite3",
        llm_provider="gemini", llm_model="gemini-4-hydrogen", llm_base_url="",
        gemini_key_source="environment", GEMINI_API_KEY=SECRET,
        llm_fallback_providers=fallback, llm_free_quota_providers="nvidia",
        nvidia_model="test-nvidia", NVIDIA_API_KEY=SECRET,
    )


def gemini_response(content):
    return httpx2.Response(200, json={
        "candidates": [{"content": {"parts": [{"text": content}]}}],
        "modelVersion": PRIVATE_RESPONSE, "usageMetadata": {"totalTokenCount": 3},
    })


def selection(*ids, status="answered"):
    return json.dumps({"status": status, "evidence_ids": list(ids)})


@pytest.fixture(autouse=True)
def capture_usage_logs(caplog):
    caplog.set_level(logging.INFO, logger="lexai.llm")


def assert_sanitized(model, caplog):
    raw = model.usage_path.read_text(encoding="utf-8")
    for prohibited in (PRIVATE_QUESTION, PRIVATE_RESPONSE, SECRET, "private-marker", "unknown-private-id"):
        assert prohibited not in raw
        assert prohibited not in caplog.text
    for row in map(json.loads, raw.splitlines()):
        assert set(row) == {
            "timestamp", "provider", "model", "status", "latency_ms", "tokens",
            "event", "reason_code", "http_status",
        }
        assert row["latency_ms"] >= 0


@pytest.mark.parametrize("bad, reason", [
    (PRIVATE_RESPONSE, FailureReason.INVALID_RESPONSE_STRUCTURE),
    (selection("unknown-private-id"), FailureReason.UNKNOWN_EVIDENCE_ID),
    (selection(PROVISION_ID + "/full", PROVISION_ID + "/full"), FailureReason.DUPLICATE_EVIDENCE_ID),
    (selection(), FailureReason.EMPTY_SELECTION),
    (selection(PROVISION_ID + "/full", status="unsupported"), FailureReason.REFUSAL_WITH_CITATIONS),
])
def test_verification_reason_and_bounded_repair(tmp_path, database, corpus, caplog, bad, reason):
    import_corpus(database, *corpus)
    responses = iter([bad, selection(PROVISION_ID + "/full")])
    calls = []
    def respond(request):
        calls.append(request.url.host)
        return gemini_response(next(responses))

    model = TextModel(settings_for(tmp_path), httpx2.Client(transport=httpx2.MockTransport(respond)))
    try:
        with database.sessions() as session:
            result = run_research(session, settings_for(tmp_path), model, "Explain section 66C", persist=False)
        assert result.status == "answered" and len(calls) == 2
        failures = [row for row in model.usage if row["status"] == "invalid_evidence_selection"]
        assert [row["reason_code"] for row in failures] == [reason.value]
        assert failures[0]["provider"] == "gemini"
        assert failures[0]["model"] == "gemini-4-hydrogen"
        assert model.usage[-1]["status"] == "verified_answer"
        assert_sanitized(model, caplog)
    finally:
        model.close()


def test_terminal_verification_failure_is_logged_twice(tmp_path, database, corpus, caplog):
    import_corpus(database, *corpus)
    calls = []
    def respond(request):
        calls.append(1)
        return gemini_response(selection("unknown-private-id"))
    model = TextModel(settings_for(tmp_path), httpx2.Client(transport=httpx2.MockTransport(respond)))
    try:
        with database.sessions() as session, pytest.raises(UnverifiedAnswer) as failed:
            run_research(session, settings_for(tmp_path), model, "Explain section 66C", persist=False)
        assert failed.value.reason_code == FailureReason.UNKNOWN_EVIDENCE_ID
        assert len(calls) == 2
        assert [r["reason_code"] for r in model.usage if r["event"] == "research_outcome"] == [
            "unknown_evidence_id", "unknown_evidence_id",
        ]
        assert_sanitized(model, caplog)
    finally:
        model.close()


def test_rate_limit_and_provider_fallback_are_distinct(tmp_path, caplog):
    calls = []
    def respond(request):
        calls.append(request.url.host)
        if request.url.host == "generativelanguage.googleapis.com":
            return httpx2.Response(429, text=PRIVATE_RESPONSE)
        return httpx2.Response(200, json={"choices": [{"message": {"content": PRIVATE_RESPONSE}}]})
    model = TextModel(settings_for(tmp_path, "nvidia"),
                      httpx2.Client(transport=httpx2.MockTransport(respond)))
    try:
        assert model.generate("private instruction", PRIVATE_QUESTION).provider == "nvidia"
        assert model.generate("private instruction", PRIVATE_QUESTION).provider == "nvidia"
        assert calls == ["generativelanguage.googleapis.com", "integrate.api.nvidia.com",
                         "integrate.api.nvidia.com"]
        assert [(r["status"], r["reason_code"]) for r in model.usage] == [
            ("rate_limited", "rate_limited"), ("success", None),
            ("rate_limited", "provider_cooldown"), ("success", None),
        ]
        assert model.usage[0]["http_status"] == 429
        assert_sanitized(model, caplog)
    finally:
        model.close()


@pytest.mark.parametrize("http_status, reason", [(429, "rate_limited"), (503, "http_error")])
def test_terminal_provider_failure_not_refusal(tmp_path, caplog, http_status, reason):
    calls = []
    def respond(request):
        calls.append(1)
        return httpx2.Response(http_status, text=PRIVATE_RESPONSE)
    model = TextModel(settings_for(tmp_path), httpx2.Client(transport=httpx2.MockTransport(respond)))
    try:
        with pytest.raises(ProviderUnavailable) as failed:
            model.generate("private instruction", PRIVATE_QUESTION)
        assert len(calls) == 1
        assert failed.value.reason_code.value == reason
        assert model.usage[-1]["event"] == "provider_terminal"
        assert model.usage[-1]["status"] == "provider_failure"
        assert model.usage[-1]["reason_code"] == reason
        assert_sanitized(model, caplog)
    finally:
        model.close()


def test_insufficiency_and_provider_refusal_separately_logged(tmp_path, database, corpus, caplog):
    import_corpus(database, *corpus)
    calls = []
    def respond(request):
        calls.append(1)
        return gemini_response(selection(status="unsupported"))
    model = TextModel(settings_for(tmp_path), httpx2.Client(transport=httpx2.MockTransport(respond)))
    try:
        with database.sessions() as session:
            local = run_research(session, settings_for(tmp_path), model,
                                 "Canadian income tax private-marker", persist=False)
            assert local.status == "unsupported" and calls == []
            assert model.usage[-1]["reason_code"] == "retrieval_insufficient"
            remote = run_research(session, settings_for(tmp_path), model, "Explain section 66C", persist=False)
            assert remote.status == "unsupported" and len(calls) == 1
            assert model.usage[-1]["reason_code"] == "provider_refusal"
            assert model.usage[-1]["status"] == "insufficient_evidence"
        assert_sanitized(model, caplog)
    finally:
        model.close()


def test_authoritative_text_and_metadata_reason_codes(database, corpus):
    import_corpus(database, *corpus)
    with database.sessions() as session:
        question = "Explain section 66C"
        items, supported = retrieve(session, question, 4, 3200)
        assert supported
        item = items[0]
        for modified, reason in [
            (replace(item, text="Invented private passage longer than twenty characters."),
             FailureReason.TEXT_MISMATCH),
            (replace(item, page_start=999), FailureReason.METADATA_MISMATCH),
            (replace(item, chunk_id="missing-chunk"), FailureReason.PROVISION_MISMATCH),
            (replace(item, text="short"), FailureReason.EXCERPT_TOO_SHORT),
        ]:
            with pytest.raises(UnverifiedAnswer) as failed:
                validate(session, selection(modified.chunk_id), {modified.chunk_id: modified}, question)
            assert failed.value.reason_code == reason


def test_q34_provider_failure_retains_retrieval_and_reason(tmp_path, real_database, caplog):
    question = "How often does IT Intermediary Rule 17 say the Review Committee shall meet?"
    attempts = []
    def respond(request):
        attempts.append(1)
        return httpx2.Response(503, text=PRIVATE_RESPONSE)

    model = TextModel(settings_for(tmp_path), httpx2.Client(transport=httpx2.MockTransport(respond)))
    retrieved = []
    try:
        with real_database.sessions() as session, pytest.raises(ProviderUnavailable) as failed:
            run_research(session, settings_for(tmp_path), model, question, persist=False,
                         retrieved_ids=retrieved)
        assert "it-rules-2021:rule:17" in retrieved
        assert failed.value.reason_code == FailureReason.HTTP_ERROR
        assert len(attempts) == 1
        assert model.usage[-1]["status"] == "provider_failure"
        assert question not in model.usage_path.read_text(encoding="utf-8")
        assert_sanitized(model, caplog)
    finally:
        model.close()


def test_q31_simulated_invalid_selection_diagnostic(tmp_path, real_database, caplog):
    question = ("Can the Ministry require a non-significant social media intermediary to comply "
                "with Rule 4 obligations where material risk exists, according to the IT Intermediary Rules?")
    model = TextModel(settings_for(tmp_path), httpx2.Client(transport=httpx2.MockTransport(
        lambda request: gemini_response(selection("unknown-private-id")),
    )))
    retrieved = []
    try:
        with real_database.sessions() as session, pytest.raises(UnverifiedAnswer) as failed:
            run_research(session, settings_for(tmp_path), model, question, persist=False,
                         retrieved_ids=retrieved)
        assert failed.value.reason_code == FailureReason.UNKNOWN_EVIDENCE_ID
        assert "it-rules-2021:rule:6" in retrieved
        assert [r["reason_code"] for r in model.usage if r["event"] == "research_outcome"] == [
            "unknown_evidence_id", "unknown_evidence_id",
        ]
        assert question not in model.usage_path.read_text(encoding="utf-8")
        assert_sanitized(model, caplog)
    finally:
        model.close()


def test_corrupted_metadata_logged_as_verification_failure(tmp_path, database, corpus, caplog, monkeypatch):
    from app.services import research

    import_corpus(database, *corpus)
    original_retrieve = research.retrieve
    def corrupted(*args, **kwargs):
        items, supported = original_retrieve(*args, **kwargs)
        return [replace(item, page_start=999) for item in items], supported

    monkeypatch.setattr(research, "retrieve", corrupted)
    model = TextModel(settings_for(tmp_path), httpx2.Client(transport=httpx2.MockTransport(
        lambda request: gemini_response(selection(PROVISION_ID + "/full")),
    )))
    try:
        with database.sessions() as session, pytest.raises(UnverifiedAnswer) as failed:
            run_research(session, settings_for(tmp_path), model, "Explain section 66C", persist=False)
        assert failed.value.reason_code == FailureReason.METADATA_MISMATCH
        assert (failed.value.provider, failed.value.model) == ("gemini", "gemini-4-hydrogen")
        assert [(r["status"], r["reason_code"]) for r in model.usage if r["event"] == "research_outcome"] == [
            ("verification_failure", "authoritative_metadata_mismatch"),
            ("verification_failure", "authoritative_metadata_mismatch"),
        ]
        assert_sanitized(model, caplog)
    finally:
        model.close()


def test_no_configured_provider_is_logged(tmp_path, caplog):
    settings = settings_for(tmp_path)
    settings.gemini_api_key = type(settings.gemini_api_key)("")
    def unexpected(request):
        pytest.fail("No provider should have been contacted")
    model = TextModel(settings, httpx2.Client(transport=httpx2.MockTransport(unexpected)))
    try:
        assert not model.providers
        with pytest.raises(ProviderUnavailable) as failed:
            model.generate("private instruction", PRIVATE_QUESTION)
        assert failed.value.reason_code == FailureReason.NO_PROVIDER
        assert model.usage[-1]["status"] == "provider_failure"
        assert model.usage[-1]["provider"] == model.usage[-1]["model"] == ""
        assert_sanitized(model, caplog)
    finally:
        model.close()
