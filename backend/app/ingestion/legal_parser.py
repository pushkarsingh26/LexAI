"""Identify statutory units without rewriting their extracted text."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from .legal_sources import Extracted, ExtractionError, Line, read_unruled_schedule

NUMBER = re.compile(r"^\[?\s*(?:(?:section|rule)\s+)?(\d{1,3}[A-Z]{0,2})\s*[.:–—]\s*", re.I)
DIVISION = re.compile(r"^(CHAPTER|PART)\s*([IVXLCDM]+[A-Z]?|\d+|[A-Z])(?:\s*[-–—:]\s*(.+))?$", re.I)
SCHEDULE = re.compile(
    r"^\[?\s*(?:(?:THE\s+)?(?:(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH)\s+)?"
    r"SCHEDULE(?:\s+([IVXLCDM]+|\d+))?|APPENDIX)(?=\s*\.?\s*(?:\]|$)|\s*[-–—:])", re.I
)
ORDINALS = {
    word: str(index)
    for index, word in enumerate("FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH".split(), 1)
}
HEADING_END = re.compile(r"(?<=[.\]])\s*[-–—]+\s*|\s+[-–—]+\s+")
OMISSION = re.compile(r"^(?:\[\s*)?(omitted|repealed)(?=\b)", re.I)
COMPONENT = re.compile(
    r"^\[?\s*(?:\((?P<label>[0-9]+[A-Za-z]?|[A-Za-z]{1,5})\)|"
    r"(?P<kind>Provided\s+(?:further\s+|also\s+)?that|"
    r"Explanations?(?:\s+\d+)?|Illustrations?(?:\s+\d+)?|Exceptions?(?:\s+\d+)?)(?=\.|:|\s|$))",
    re.I,
)
UNRULED_SCHEDULES = {
    ("it-act-2000", "1"): (("Description of documents or transactions",), (110,)),
    ("it-act-2000", "2"): (("Description", "Procedure"), (125, 355)),
    ("dpdp-act-2023", "1"): (("Breach of provisions", "Penalty"), (110, 365)),
}


@dataclass
class Unit:
    kind: str
    number: str
    heading: str
    start: int
    body_offset: int
    chapter: tuple[str, str | None] | None
    part: str | None


def clean_heading(text: str) -> str:
    return " ".join(text.strip().rstrip(".").split())


def canonical(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def get_heading(lines: list[Line], index: int) -> tuple[str, str, int] | None:
    line = lines[index]
    match = NUMBER.match(line.text)
    if not match or line.bold is False:
        return None
    number = match[1].upper()
    candidates = [line.text]
    for continuation in lines[index + 1:index + 4]:
        if NUMBER.match(continuation.text) or DIVISION.fullmatch(continuation.text):
            break
        candidates.append(continuation.text)
    text = "\n".join(candidates)
    remainder = text[match.end():]
    if re.match(r"\(1\) [^:\n]+:", remainder):
        embedded_heading = re.match(r"\(1\) ([^:\n]+):", remainder)
        return number, clean_heading(embedded_heading[1]), match.end()
    end = HEADING_END.search(remainder)
    # Omitted headings can use a closed editorial bracket without a dash.
    omitted = re.search(r"\]\s*(?=(?:omitted|repealed)\b)", remainder, re.I)
    if omitted and (not end or omitted.start() < end.start()):
        return number, clean_heading(remainder[:omitted.end()]), match.end() + omitted.end()
    if end and len(remainder[:end.start()].split()) <= 32:
        return number, clean_heading(remainder[:end.start()]), match.end() + end.end()
    if OMISSION.match(remainder):
        return number, clean_heading(line.text[match.end():]), match.end()
    if line.bold is True and line.page is None:
        # Semantic HTML heading, with the body in subsequent blocks.
        return number, clean_heading(line.text[match.end():]), len(line.text)
    return None


def arrangement(lines: list[Line]) -> dict[str, str]:
    entries: dict[str, str] = {}
    current = None
    for line in lines:
        match = NUMBER.match(line.text)
        if match:
            current = match[1].upper()
            entries[current] = line.text[match.end():]
        elif (
            DIVISION.fullmatch(line.text) or SCHEDULE.match(line.text)
            or line.text.upper() in {"SECTIONS", "RULES"}
            or (line.bbox and line.bbox[0] > 170)
        ):
            current = None
        elif current and len(line.text) < 200:
            entries[current] += " " + line.text
    return entries


def subordinate_index(
    record_id: str, lines: list[Line], body_offset: int, text_length: int
) -> list[dict]:
    nodes: list[dict] = []
    stack: list[tuple[int, dict, float | None]] = []
    occurrences: Counter = Counter()
    offset = 0
    for line in lines:
        start = max(0, body_offset - offset)
        prefix = len(line.text[start:]) - len(line.text[start:].lstrip(" \t"))
        match = COMPONENT.match(line.text[start + prefix:])
        if match:
            marker = match["label"] or match["kind"]
            label = marker.lower()
            indent = line.bbox[0] if line.bbox else None
            if match["kind"]:
                kind = label.split()[0]
                kind = {"provided": "proviso", "illustrations": "illustration",
                        "explanations": "explanation", "exceptions": "exception"}.get(kind, kind)
                depth = 2
            elif marker[0].isdigit():
                kind, depth = "subsection", 1
            else:
                clause = next((entry for entry in reversed(stack) if entry[1]["type"] == "clause"), None)
                roman = re.fullmatch(r"(?:i{1,3}|iv|vi{0,3}|ix|x[ivx]*)", label)
                previous = clause[1]["label"].lower() if clause else ""
                follows_letter = len(label) == 1 and previous.startswith(chr(ord(label) - 1))
                nested = clause and (
                    (indent is not None and clause[2] is not None and indent > clause[2] + 4)
                    or (label != "i" and len(label) > 1)
                    or (indent is None and not follows_letter)
                )
                kind, depth = ("subclause", 3) if roman and nested and not follows_letter else ("clause", 2)

            position = offset + start + prefix
            while stack and stack[-1][0] >= depth:
                _, previous_node, _ = stack.pop()
                previous_node["text_end"] = position
            parent = stack[-1][1]["id"] if stack else record_id
            stem = f"{parent}/{kind}-{label.replace(' ', '-')}"
            occurrences[stem] += 1
            identifier = stem if occurrences[stem] == 1 else f"{stem}-{occurrences[stem]}"
            node = {"id": identifier, "parent_id": parent, "type": kind, "label": marker,
                    "page_start": line.page, "text_start": position, "text_end": text_length}
            nodes.append(node)
            stack.append((depth, node, indent))
        offset += len(line.text) + 1
    # Offsets identify the original text range of each component, including its children.
    line_ends = []
    offset = 0
    for line in lines:
        offset += len(line.text) + 1
        line_ends.append((offset, line.page))
    for node in nodes:
        node["page_end"] = next(page for end, page in line_ends if end >= node["text_end"])
    return nodes


def make_record(unit: Unit, lines: list[Line], source: dict, extracted: Extracted) -> dict:
    identifier = f"{source['document_id']}:{unit.kind}:{unit.number}"
    text = "\n".join(line.text for line in lines)
    fragments = defaultdict(list)
    for line in lines:
        if line.page is not None:
            fragments[line.page].append({"bbox": line.bbox, "text": line.source_text or line.text})
    omitted = OMISSION.match(text[unit.body_offset:].lstrip())
    if not omitted and unit.kind == "schedule":
        omitted = re.search(r"^\[?[^\n]+SCHEDULE\.?\]\s*(omitted|repealed)", text, re.I)
    record = {
        "id": identifier, "document_id": source["document_id"], "document_title": source["title"],
        "document_version": source["version"], "provision_type": unit.kind,
        "provision_number": unit.number, "heading": unit.heading,
        "chapter_number": unit.chapter[0] if unit.chapter else None,
        "chapter_heading": unit.chapter[1] if unit.chapter else None, "part_number": unit.part,
        "parent_id": None, "text": text, "search_text": " ".join(text.split()),
        "body_text_offset": unit.body_offset, "page_start": lines[0].page, "page_end": lines[-1].page,
        "source_url": source["download_url"], "source_sha256": source["sha256"],
        "legal_status": source["legal_status"], "verification_status": source["verification_status"],
        "provision_status": omitted[1].lower() if omitted else None,
        "source_fragments": [{"page": page, "lines": items} for page, items in fragments.items()],
        "components": subordinate_index(identifier, lines, unit.body_offset, len(text))
        if not omitted and unit.kind in {"section", "rule"} else [],
    }
    if unit.kind == "schedule":
        record["tables"] = [
            {"page": page, **table}
            for page, items in fragments.items() for table in extracted.tables.get(page, [])
            if min(item["bbox"][1] for item in items) <= table["bbox"][1] + 3
            and max(item["bbox"][3] for item in items) >= table["bbox"][3] - 18
        ]
        layout = UNRULED_SCHEDULES.get((source["document_id"], unit.number))
        if layout:
            record["tables"].append(read_unruled_schedule(lines, *layout))
    return record


def parse_document(extracted: Extracted, source: dict) -> tuple[list[dict], dict]:
    lines = extracted.lines
    kind = "section" if source["document_type"] == "act" else "rule"
    arrangement_start = next(
        (i for i, line in enumerate(lines) if line.text.upper() in {"ARRANGEMENT OF SECTIONS", "ARRANGEMENT OF RULES"}),
        None,
    )
    scan_start = (arrangement_start + 1) if arrangement_start is not None else 0
    anchor = next(
        (i for i in range(scan_start, len(lines)) if get_heading(lines, i)
         and (arrangement_start is None or HEADING_END.search(lines[i].text))),
        None,
    )
    if anchor is None:
        raise ExtractionError("no substantive provision headings found")
    start = next(
        (i for i in range(anchor - 1, scan_start - 1, -1) if DIVISION.fullmatch(lines[i].text)),
        anchor,
    )
    reference = arrangement(lines[scan_start:start]) if arrangement_start is not None else {}
    records = []
    current = None
    chapter = None
    part = None
    terminal = len(lines)
    typography = []
    minor_warnings = []

    def finish(end: int) -> None:
        if current is not None:
            records.append(make_record(current, lines[current.start:end], source, extracted))

    for index in range(start, len(lines)):
        line = lines[index]
        if line.text.upper() == "STATEMENT OF OBJECTS AND REASONS" or re.match(r"^\[F\. No\.", line.text):
            terminal = index
            break
        in_annex = current is not None and current.kind in {"schedule", "appendix"}
        schedule = SCHEDULE.match(line.text)
        if schedule and (line.bold is not False or line.text.isupper() or line.text.startswith("[")):
            finish(index)
            is_appendix = schedule[0].upper().startswith("APPENDIX")
            number = ORDINALS.get((schedule[1] or "").upper(), schedule[2] or "1")
            annex_kind = "appendix" if is_appendix else "schedule"
            current = Unit(annex_kind, number, clean_heading(schedule[0].lstrip("[")),
                           index, len(schedule[0]), None, None)
            continue
        if in_annex:
            continue
        division = DIVISION.fullmatch(line.text)
        if division:
            finish(index)
            current = None
            mode, number, label = division.groups()
            if not label and index + 1 < len(lines):
                following = lines[index + 1]
                if not NUMBER.match(following.text) and not DIVISION.fullmatch(following.text):
                    label = following.text
            if mode.upper() == "CHAPTER":
                chapter = (number.upper(), label)
            else:
                part, chapter = number.upper(), None
            continue

        match = NUMBER.match(line.text)
        if match and line.bold is True:
            typography.append(match[1].upper())
        heading = get_heading(lines, index)
        if heading:
            finish(index)
            number, title, body = heading
            current = Unit(kind, number, title, index, body, chapter, part)
    finish(terminal)

    ids = Counter(record["id"] for record in records)
    duplicates = sorted(identifier for identifier, count in ids.items() if count > 1)
    provisions = [record for record in records if record["provision_type"] == kind]
    observed = {record["provision_number"]: record for record in provisions}
    expected = set(reference or typography or observed)
    if not reference:
        base_numbers = [int(number) for number in expected if number.isdecimal()]
        if base_numbers:
            expected.update(str(number) for number in range(1, max(base_numbers) + 1))
    missing = sorted(expected - observed.keys())
    unexpected = sorted(observed.keys() - expected)

    for number, title in reference.items():
        if number not in observed:
            continue
        record = observed[number]
        if record["provision_status"] and canonical(title) == record["provision_status"]:
            continue
        if canonical(title) != canonical(record["heading"]):
            minor_warnings.append({"code": "arrangement_heading_differs", "record_id": record["id"],
                                   "arrangement_heading": title, "body_heading": record["heading"]})

    invalid_pages = []
    malformed = []
    for record in records:
        if extracted.page_range:
            first, last = extracted.page_range
            if not first <= record["page_start"] <= record["page_end"] <= last:
                invalid_pages.append(record["id"])
        if (not record["heading"] or "\ufffd" in record["text"]
            or (record["provision_type"] in {"section", "rule"} and not record["provision_status"]
                and not re.search(r"\w", record["text"][record["body_text_offset"]:]))):
            malformed.append(record["id"])
    report = {
        "document_id": source["document_id"], "sections": len(provisions) if kind == "section" else 0,
        "rules": len(provisions) if kind == "rule" else 0, "records": len(records),
        "schedules": sum(record["provision_type"] == "schedule" for record in records),
        "appendices": sum(record["provision_type"] == "appendix" for record in records),
        "components": sum(len(record["components"]) for record in records),
        "comparison_basis": "source arrangement" if reference else "source heading styles and numbering",
        "comparison_identifiers": list(reference) if reference else list(dict.fromkeys(typography)),
        "duplicate_identifiers": duplicates, "missing_identifiers": missing,
        "unexpected_identifiers": unexpected, "malformed_provisions": malformed,
        "physical_page_count": extracted.page_count, "source_page_range": extracted.page_range,
        "invalid_page_references": invalid_pages, "page_references_valid": not invalid_pages,
        "warnings": minor_warnings,
        "manual_review": sorted(set(
            malformed + invalid_pages + duplicates + [warning["record_id"] for warning in minor_warnings]
        )),
    }
    return records, report
