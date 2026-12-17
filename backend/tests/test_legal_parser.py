import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pymupdf
import pytest

from app.ingestion.legal_parser import parse_document
from app.ingestion.legal_sources import (
    Extracted,
    ExtractionError,
    Line,
    extract_html,
    extract_pdf,
    verify_english_range,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE = {
    "document_id": "test-act", "title": "Test Act", "version": "Edition 1",
    "document_type": "act", "download_url": "https://example.gov.in/test.pdf",
    "sha256": "a" * 64, "legal_status": "edition_snapshot", "verification_status": "verified",
}


def fixture_lines(*pages):
    return Extracted(
        [Line(text, page) for page, lines in enumerate(pages, 1) for text in lines],
        page_count=len(pages), page_range=(1, len(pages)),
    )


def test_act_excludes_arrangement_and_preserves_multipage_components():
    extracted = fixture_lines(
        ["ARRANGEMENT OF SECTIONS", "CHAPTER I", "PRELIMINARY",
         "1. Short title.", "66C. Identity.", "THE SCHEDULE."],
        ["CHAPTER I", "PRELIMINARY", "1. Short title.—(1) The Act applies.",
         "(a) the first condition;", "(i) a specific condition."],
        ["Provided that an exception applies.", "Explanation.— This is the explanation.",
         "Illustration.— A applies.", "(2) The final subsection.",
         "66C. Identity.— The next provision.", "THE SCHEDULE", "1. Schedule item."],
    )
    records, report = parse_document(extracted, SOURCE)
    first, alpha, schedule = records
    assert report["comparison_basis"] == "source arrangement"
    assert report["missing_identifiers"] == report["unexpected_identifiers"] == []
    assert first["id"] == "test-act:section:1"
    assert first["chapter_heading"] == "PRELIMINARY"
    assert (first["page_start"], first["page_end"]) == (2, 3)
    assert [item["page"] for item in first["source_fragments"]] == [2, 3]
    assert first["source_url"] == SOURCE["download_url"]
    assert first["source_sha256"] == SOURCE["sha256"]
    nodes = first["components"]
    assert [node["type"] for node in nodes] == [
        "subsection", "clause", "subclause", "proviso", "explanation", "illustration", "subsection",
    ]
    assert nodes[2]["parent_id"] == nodes[1]["id"]
    assert first["text"][nodes[-1]["text_start"]:nodes[-1]["text_end"]] == "(2) The final subsection."
    assert alpha["provision_number"] == "66C"
    assert schedule["text"].endswith("1. Schedule item.")
    assert parse_document(extracted, SOURCE) == (records, report)


def test_rule_omission_and_duplicate_are_detectable():
    source = {**SOURCE, "document_type": "rules"}
    extracted = fixture_lines(["1. [Prior rule.]—Omitted by a notification.",
                               "1. Another title.— Duplicate number."])
    records, report = parse_document(extracted, source)
    assert records[0]["provision_status"] == "omitted"
    assert records[0]["components"] == []
    assert report["duplicate_identifiers"] == ["test-act:rule:1"]


def test_html_semantic_headings_ignore_navigation_and_preserve_list_labels():
    extracted = extract_html(b"""
      <html><body><nav>1. Fake heading.</nav>
        <main><div class="toc"><p>1. False heading.</p></div>
        <h2>Section 1 &mdash; Definition</h2>
        <p>(1) The <strong>Act</strong> applies.</p>
        <ol><li>(a) Covered text.<ol><li>(i) Nested text.</li></ol></li></ol>
        <p lang="hi">Excluded translation</p>
        <h2>Section 2. Application</h2><p>Application text.</p></main>
      </body></html>""")
    records, report = parse_document(extracted, SOURCE)
    assert report["rules"] == 0
    assert [record["heading"] for record in records] == ["Definition", "Application"]
    assert records[0]["text"].count("(i) Nested text.") == 1
    assert records[0]["page_start"] is None
    assert "False heading" not in records[0]["text"]
    assert "Excluded translation" not in records[0]["text"]


def test_bilingual_range_verification_uses_neighboring_pages():
    class Page:
        def __init__(self, text):
            self.text = text

        def get_text(self):
            return self.text

    pdf = [Page("नियम " * 150), Page("English rules " * 40), Page("English schedule " * 40)]
    verify_english_range(pdf, 2, 3)
    with pytest.raises(ExtractionError, match="physical PDF page 1"):
        verify_english_range(pdf, 1, 3)


@pytest.mark.parametrize("data", [b"<html>not a PDF</html>", b"%PDF-1.7\ntruncated"])
def test_invalid_pdf_fails_explicitly(data):
    with pytest.raises(ExtractionError):
        extract_pdf(data)


def test_missing_provision_headings_fail_explicitly():
    with pytest.raises(ExtractionError, match="no substantive"):
        parse_document(fixture_lines(["(1) Unattached subsection."]), SOURCE)


@pytest.fixture(scope="module")
def official_records(tmp_path_factory):
    registry = json.loads((ROOT / "data/sources.json").read_text(encoding="utf-8"))
    sources = {source["document_id"]: source for source in registry["documents"]
               if source["corpus_role"] == "core"}
    if any(not (ROOT / source["local_path"]).exists() for source in sources.values()):
        pytest.skip("official PDFs are local artifacts; run scripts/download_corpus.py")
    output = tmp_path_factory.mktemp("corpus")
    command = [sys.executable, str(ROOT / "scripts/parse_corpus.py"), "--output", str(output)]
    subprocess.run(command, cwd=ROOT, check=True, capture_output=True, timeout=25)
    files = ("provisions.jsonl", "source_notes.json", "parsing_report.json")
    before = {name: hashlib.sha256((output / name).read_bytes()).hexdigest() for name in files}
    subprocess.run(command, cwd=ROOT, check=True, capture_output=True, timeout=25)
    assert before == {name: hashlib.sha256((output / name).read_bytes()).hexdigest() for name in files}
    records = [json.loads(line) for line in (output / files[0]).read_text(encoding="utf-8").splitlines()]
    report = json.loads((output / files[2]).read_text(encoding="utf-8"))
    return sources, records, report


def test_official_corpus_identifiers_and_page_coverage(official_records):
    sources, records, report = official_records
    assert report["status"] == "pass"
    assert report["documents_processed"] == len(sources)
    assert {record["document_id"] for record in records} == sources.keys()
    assert len({record["id"] for record in records}) == len(records)
    for document in report["documents"]:
        assert not document["missing_identifiers"]
        assert not document["unexpected_identifiers"]
        assert not document["malformed_provisions"]
        assert document["page_references_valid"]
    for record in records:
        assert record["source_sha256"] == sources[record["document_id"]]["sha256"]
        pages = [fragment["page"] for fragment in record["source_fragments"]]
        assert pages == sorted(set(pages))
        assert pages[0] == record["page_start"] and pages[-1] == record["page_end"]
        if record["document_id"] == "dpdp-rules-2025":
            assert 24 <= pages[0] <= pages[-1] <= 41


@pytest.mark.parametrize(("identifier", "fragment", "multipage"), [
    ("it-act-2000:section:66C", "Punishment for identity theft", False),
    ("it-act-2000:section:70B", "Indian Computer Emergency Response Team", False),
    ("it-act-2000:section:87", "Power of Central Government to make rules", True),
    ("dpdp-act-2023:section:6", "Consent", True),
    ("dpdp-act-2023:section:21", "Disqualifications for appointment", False),
    ("dpdp-rules-2025:rule:10", "Verifiable consent for processing of personal data of child", True),
    ("dpdp-rules-2025:rule:23", "Calling for information from Data Fiduciary", False),
    ("it-rules-2021:rule:3", "Due diligence by an intermediary", True),
    ("it-rules-2021:rule:3A", "Appeal to Grievance Appellate Committee", False),
])
def test_official_citations_can_be_located(official_records, identifier, fragment, multipage):
    sources, records, _ = official_records
    record = next(record for record in records if record["id"] == identifier)
    source = sources[record["document_id"]]
    assert fragment in record["search_text"]
    assert (record["page_end"] > record["page_start"]) == multipage
    with pymupdf.open(ROOT / source["local_path"]) as pdf:
        page = pdf[record["page_start"] - 1]
        first_line = record["source_fragments"][0]["lines"][0]
        clip = pymupdf.Rect(first_line["bbox"]) + (-0.5, -0.5, 0.5, 0.5)
        plain = lambda text: re.sub(r"\s+", "", text)
        assert plain(first_line["text"]) in plain(page.get_text(clip=clip))


def test_official_omissions_notes_and_schedule_rows(official_records):
    _, records, _ = official_records
    lookup = {record["id"]: record for record in records}
    assert lookup["it-act-2000:section:66A"]["provision_status"] == "omitted"
    assert lookup["it-act-2000:schedule:3"]["provision_status"] == "omitted"
    first = lookup["it-act-2000:schedule:1"]["tables"][0]["rows"]
    assert first[-1]["cells"] == ["[***]"]
    assert len(first) == len({row["number"] for row in first})
    second = lookup["it-act-2000:schedule:2"]["tables"][0]["rows"]
    assert [row["number"] for row in second] == ["1", "2"]
    assert second[-1]["page_end"] == 41
    assert "Ins. by S.O." not in lookup["it-act-2000:schedule:2"]["text"]
    penalties = lookup["dpdp-act-2023:schedule:1"]
    assert penalties["page_start"] == penalties["page_end"] == 24
    assert "fifty crore rupees" in " ".join(penalties["tables"][0]["rows"][-1]["cells"][-1].split())
    assert {table["page"] for table in lookup["dpdp-rules-2025:schedule:7"]["tables"]} == {40, 41}
