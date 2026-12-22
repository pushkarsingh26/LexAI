import json

import pytest

from app.core.config import Settings
from app.services.research import run_research
from app.services.llm import Generation
from test_fts import real_database


class SelectAll:
    def generate(self, instructions, evidence):
        self.items = json.loads(evidence)["evidence"]
        return Generation(json.dumps({
            "status": "answered",
            "evidence_ids": [item["evidence_id"] for item in self.items],
        }), "mock", "mock")


@pytest.mark.parametrize("question, target, required", [
    ("Under the DPDP Act, how easy must withdrawing consent be relative to granting it?",
     "dpdp-act-2023:section:6", ("comparable to the ease", "at any time")),
    ("Under the DPDP Act, is revoking consent as easy as giving consent?",
     "dpdp-act-2023:section:6", ("comparable to the ease", "at any time")),
    ("Under the DPDP Act, when may a fiduciary retain data despite a request for erasure?",
     "dpdp-act-2023:section:12", ("previously given consent", "necessary for the specified purpose", "compliance with")),
    ("Under the DPDP Act, when may a fiduciary keep data after receiving a request for deletion?",
     "dpdp-act-2023:section:12", ("previously given consent", "necessary for the specified purpose", "compliance with")),
    ("Under the indexed IT Intermediary Rules, how is the grievance appeal process conducted from filing to decision?",
     "it-rules-2021:rule:3A", ("through digital mode", "from filing of appeal")),
    ("Under the IT Intermediary Rules, is the appeal conducted online from lodging to decision?",
     "it-rules-2021:rule:3A", ("through digital mode", "from filing of appeal")),
])
def test_operational_selection(real_database, question, target, required):
    model = SelectAll()
    with real_database.sessions() as session:
        result = run_research(session, Settings(), model, question, persist=False)
    assert result.status == "answered"
    assert [citation.provision_id for citation in result.citations] == [target]
    assert all(phrase in result.answer for phrase in required)
    if target.endswith(":6"):
        assert "Illustration" not in result.answer
    if target.endswith(":3A"):
        assert "publisher" not in result.answer

@pytest.mark.parametrize("question, wrong_id, target", [
    ("Under the DPDP Act, how easy must withdrawing consent be relative to granting it?",
     "dpdp-act-2023:section:6/subsection-5", "dpdp-act-2023:section:6"),
    ("Under the DPDP Act, when may a fiduciary retain data despite a request for erasure?",
     "dpdp-act-2023:section:8/subsection-7", "dpdp-act-2023:section:12"),
    ("Under the indexed IT Intermediary Rules, how is the grievance appeal process conducted from filing to decision?",
     "it-rules-2021:rule:10/full", "it-rules-2021:rule:3A"),
])
def test_irrelevant_selection_rejected_and_repaired(real_database, question, wrong_id, target):
    class SelectWrongFirst(SelectAll):
        calls = 0

        def generate(self, instructions, evidence):
            self.calls += 1
            valid = super().generate(instructions, evidence)
            if self.calls == 1:
                correct_id = self.items[0]["evidence_id"]
                return Generation(json.dumps({
                    "status": "answered", "evidence_ids": [correct_id, wrong_id],
                }), "mock", "mock")
            return valid

    model = SelectWrongFirst()
    retrieved_ids = []
    with real_database.sessions() as session:
        result = run_research(
            session, Settings(), model, question, persist=False, retrieved_ids=retrieved_ids,
        )
    assert model.calls == 2
    assert [citation.provision_id for citation in result.citations] == [target]
    assert target in retrieved_ids
    assert len(retrieved_ids) == len(set(retrieved_ids))
