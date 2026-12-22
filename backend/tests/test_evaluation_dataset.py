import json
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_evaluation_dataset():
    cases = json.loads((ROOT / "data/evaluation/questions.json").read_text(encoding="utf-8"))
    assert len(cases) == len({case["id"] for case in cases}) == 40
    assert len({case["question"] for case in cases}) == 40
    assert Counter(case["category"] for case in cases) == {
        "it-act-2000": 12, "dpdp-act-2023": 10, "dpdp-rules-2025": 6,
        "it-rules-2021": 6, "out-of-scope": 6,
    }
    with sqlite3.connect((ROOT / "data/lexai.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        for case in cases:
            assert case["question"].strip() and case["rationale"].strip()
            ids = case["expected_provision_ids"]
            if case["category"] == "out-of-scope":
                assert case["expected_outcome"] == "refusal" and ids == []
                continue
            assert case["expected_outcome"] == "answer" and len(ids) == 1
            row = db.execute("SELECT document_id, text FROM sections WHERE id = ?", (ids[0],)).fetchone()
            assert row and row[0] == case["category"]
            evidence = case["rationale"].removeprefix("Indexed provision states: ").removesuffix(".")
            assert evidence in " ".join(row[1].split())
