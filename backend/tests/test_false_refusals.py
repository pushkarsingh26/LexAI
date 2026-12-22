import json
from pathlib import Path

import pytest

from app.core.config import Settings
from app.services.llm import Generation
from app.services.research import run_research, UnverifiedAnswer
from test_fts import real_database


ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "data/evaluation/questions.json").read_text(encoding="utf-8"))
REFUSALS = [case for case in CASES if case["expected_outcome"] == "refusal"]


class EvidencePicker:
    def __init__(self, targets):
        self.targets = targets
        self.calls = 0

    def generate(self, instructions, evidence):
        self.calls += 1
        items = json.loads(evidence)["evidence"]
        return Generation(json.dumps({
            "status": "answered",
            "evidence_ids": [item["evidence_id"] for item in items
                             if item["provision_id"] in self.targets],
        }), "mock", "mock")


@pytest.mark.parametrize("question, targets, expected", [
    ("What age is an adult under DPDP Rule 10 for checking parental consent?",
     {"dpdp-rules-2025:rule:10"}, ("completed the age of eighteen years",)),
    ("What age is an adult under the DPDP Rules?",
     {"dpdp-rules-2025:rule:10"}, ("completed the age of eighteen years",)),
    ("How old is an adult as defined under DPDP Rule 10?",
     {"dpdp-rules-2025:rule:10"}, ("completed the age of eighteen years",)),
    ("What does the text of IT Intermediary Rule 7 state about section 79(1) protection on non-observance?",
     {"it-rules-2021:rule:7"}, ("section 79 of the Act shall not be applicable",)),
    ("Under IT Intermediary Rule 7, is section 79 immunity lost on non-compliance?",
     {"it-rules-2021:rule:7"}, ("section 79 of the Act shall not be applicable",)),
    ("Compare IT Act section 79 and IT Intermediary Rule 7 on intermediary liability.",
     {"it-act-2000:section:79", "it-rules-2021:rule:7"},
     ("shall not be liable", "shall not be applicable")),
    ("What do the DPDP Act and DPDP Rules say about the ease of withdrawing consent?",
     {"dpdp-act-2023:section:6", "dpdp-rules-2025:rule:3"},
     ("comparable to the ease", "comparable to that")),
    ("Compare IT Intermediary Rule 7 and section 79 on intermediary liability.",
     {"it-act-2000:section:79", "it-rules-2021:rule:7"},
     ("shall not be liable", "shall not be applicable")),
    ("Compare section 4 of the IT Act and section 4 of the DPDP Act.",
     {"it-act-2000:section:4", "dpdp-act-2023:section:4"},
     ("electronic form", "lawful purpose")),
])
def test_supported_definition_and_cross_references(real_database, question, targets, expected):
    model = EvidencePicker(targets)
    retrieved_ids = []
    with real_database.sessions() as session:
        result = run_research(session, Settings(), model, question, persist=False,
                              retrieved_ids=retrieved_ids)
    assert result.status == "answered"
    assert {citation.provision_id for citation in result.citations} == targets
    assert all(phrase in " ".join(result.answer.split()) for phrase in expected), result.answer
    assert model.calls == 1
    if targets == {"it-rules-2021:rule:7"}:
        assert "it-act-2000:section:79" in retrieved_ids
    if targets == {"dpdp-rules-2025:rule:10"}:
        assert "Illustration" not in result.answer
        assert "adult" in result.answer


@pytest.mark.parametrize("question", [
    "What does IT Intermediary Rule 7 say about section 999?",
    "What does IT Intermediary Rule 7 say about section 66C?",
    "What does IT Intermediary Rule 7 say about section 79(2)?",
    "What does IT Act and DPDP Act say about Canadian tax deadlines?",
    "Compare IT Act section 79 and IT Intermediary Rule 7 on Canadian tax deadlines.",
    "Compare section 4 of the IT Act and section 999 of the DPDP Act.",
    "Compare section 4 and section 5 of the IT Act and DPDP Act.",
    *[case["question"] for case in REFUSALS],
])
def test_refusals_never_call_provider(real_database, question):
    model = EvidencePicker(set())
    with real_database.sessions() as session:
        result = run_research(session, Settings(), model, question, persist=False)
    assert result.status == "unsupported"
    assert result.citations == []
    assert model.calls == 0


@pytest.mark.parametrize("question, selected", [
    ("Compare IT Act section 79 and IT Intermediary Rule 7 on intermediary liability.",
     {"it-rules-2021:rule:7"}),
    ("Compare IT Intermediary Rule 7 and section 79 on intermediary liability.",
     {"it-rules-2021:rule:7"}),
    ("What do the DPDP Act and DPDP Rules say about the ease of withdrawing consent?",
     {"dpdp-act-2023:section:6"}),
])
def test_multi_instrument_answer_requires_both_sources(real_database, question, selected):
    model = EvidencePicker(selected)
    with real_database.sessions() as session, pytest.raises(UnverifiedAnswer):
        run_research(session, Settings(), model, question, persist=False)
    assert model.calls == 2
