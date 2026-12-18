import json
from pathlib import Path

import pytest
from sqlalchemy import text

from app.core.database import Database
from app.ingestion.store_corpus import import_corpus
from app.retrieval.legal import retrieve
from app.services.knowledge import get_section, list_chunks
from test_knowledge import corpus, database, PROVISION_ID

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "evaluation/retrieval_smoke.json").read_text(encoding="utf-8"))


def test_repeated_index_and_ingestion_keep_unique_projection_rows(database, corpus):
    assert import_corpus(database, *corpus)["inserted"]["sections"] == 2
    assert database.initialize_schema() == {"sections": 2, "chunks": 3}
    assert database.initialize_schema() == {"sections": 2, "chunks": 3}
    assert import_corpus(database, *corpus)["inserted"] == {
        "documents": 0, "sections": 0, "chunks": 0,
    }
    with database.sessions() as session:
        assert session.execute(text("SELECT count(DISTINCT section_id) FROM section_fts")).scalar_one() == 2
        assert session.execute(text("SELECT count(DISTINCT chunk_id) FROM chunk_fts")).scalar_one() == 3
        columns = session.execute(text("""
            SELECT document_name, identifier, heading, body FROM section_fts WHERE section_id = :id
        """), {"id": PROVISION_ID}).one()
        assert columns.document_name == "Sample Act"
        assert "section 66C" in columns.identifier
        assert columns.heading == "Sample"
        assert columns.body == get_section(session, PROVISION_ID).text
        assert not session.execute(text("PRAGMA foreign_key_check")).all()


def test_fts_special_queries_preserve_exact_citation_and_schema(database, corpus):
    import_corpus(database, *corpus)
    with database.sessions() as session:
        evidence, supported = retrieve(session, '"(exact)" AND (section 66C)!!!', 4, 3200)
        assert supported and evidence[0].section_id == PROVISION_ID
        original = get_section(session, PROVISION_ID)
        assert evidence[0].text == original.text
        assert evidence[0].source_url == original.provenance["source_url"]
        assert evidence[0].source_sha256 == original.provenance["source_sha256"]
        for question in ('"', "   ", "*) OR --", "section 999; DROP TABLE sections;"):
            result, supported = retrieve(session, question, 4, 3200)
            assert not supported
            if question != "section 999; DROP TABLE sections;":
                assert not result
        assert get_section(session, PROVISION_ID) is not None


@pytest.fixture(scope="module")
def real_database(tmp_path_factory):
    processed = ROOT / "data/processed/provisions.jsonl"
    if not processed.exists():
        pytest.skip("Reproduce the official corpus to run the retrieval smoke test")
    database = Database(tmp_path_factory.mktemp("fts") / "knowledge.sqlite3")
    database.initialize_schema()
    import_corpus(database, ROOT / "data/sources.json", processed)
    yield database
    database.engine.dispose()


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_official_fts_smoke(real_database, case):
    with real_database.sessions() as session:
        evidence, supported = retrieve(session, case["question"], 4, 3200)
        ids = [item.section_id for item in evidence]
        assert supported == case["supported"]
        if "top" in case:
            assert ids[0] == case["top"]
        assert set(case.get("contains", [])) <= set(ids)
        for item in evidence:
            original = get_section(session, item.section_id)
            chunk = next(c for c in list_chunks(session, item.section_id) if c.id == item.chunk_id)
            assert item.text in chunk.text
            assert item.source_url == original.provenance["source_url"]
            assert item.source_sha256 == original.provenance["source_sha256"]
            assert (item.page_start, item.page_end) == (chunk.page_start, chunk.page_end)


def test_explicit_id_precedes_unrelated_keyword(real_database):
    with real_database.sessions() as session:
        evidence, supported = retrieve(
            session, "it-act-2000:section:66C electronic governance", 4, 3200,
        )
        assert not supported and evidence[0].section_id == "it-act-2000:section:66C"
        matches, supported = retrieve(session, "Section 2", 1, 3200)
        assert len(matches) == 1 and not supported
        matches, supported = retrieve(session, "66C", 4, 3200)
        assert supported and matches[0].section_id == "it-act-2000:section:66C"
        matches, supported = retrieve(session, "2", 4, 3200)
        assert not supported and len(matches) > 1


@pytest.mark.parametrize("question, expected", [
    ("Someone dishonestly uses another person's password or digital signature. What offence is that?", "it-act-2000:section:66C"),
    ("Can a person withdraw permission to process their personal information?", "dpdp-act-2023:section:6"),
    ("What technical protections must a data fiduciary implement to prevent personal data breaches?", "dpdp-rules-2025:rule:6"),
])
def test_paraphrased_answerability(real_database, question, expected):
    with real_database.sessions() as session:
        evidence, supported = retrieve(session, question, 4, 3200)
        assert supported and expected in {item.section_id for item in evidence}


@pytest.mark.parametrize("question", [
    "What is the Canadian income tax deadline under section 66C of the IT Act?",
    "What is the penalty for identity theft on Mars under the IT Act?",
    "Explain section 2",
])
def test_unsupported_questions_have_verified_suggestions(real_database, question):
    with real_database.sessions() as session:
        evidence, supported = retrieve(session, question, 4, 3200)
        assert not supported and evidence
        for item in evidence:
            assert item.text in get_section(session, item.section_id).text
