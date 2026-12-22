"""Read legal texts with physical page and source-layout information."""

import re
from dataclasses import dataclass, field

import pymupdf
from bs4 import BeautifulSoup


class ExtractionError(ValueError):
    """The supplied source cannot be extracted or verified."""


@dataclass(frozen=True)
class Line:
    text: str
    page: int | None = None
    bold: bool | None = None
    bbox: tuple[float, float, float, float] | None = None
    source_text: str | None = None


@dataclass
class Extracted:
    lines: list[Line]
    notes: dict[int, list[str]] = field(default_factory=dict)
    tables: dict[int, list[dict]] = field(default_factory=dict)
    page_count: int | None = None
    page_range: tuple[int, int] | None = None


NOTE_START = re.compile(
    r"^\d{1,2}\.?\s*(?:subs?\.|ins\.|vide\b|omitted\b|the\b|words\b|clause\b|"
    r"certain\b|repealed\b|serial\b|for\b|renumbered\b|section\b|proviso\b|"
    r"\d{1,2}(?:st|nd|rd|th)\s+[a-z]+,?\s+\d{4})", re.I
)


def script_letters(text: str, pattern: str) -> int:
    return len(re.findall(pattern, text))


def verify_english_range(pdf: pymupdf.Document, first: int, last: int) -> None:
    for number in range(max(1, first - 1), min(len(pdf), last + 1) + 1):
        text = pdf[number - 1].get_text()
        latin = script_letters(text, r"[A-Za-z]")
        devanagari = script_letters(text, r"[\u0900-\u097f]")
        english = latin > 150 and latin > devanagari * 4
        if english != (first <= number <= last):
            raise ExtractionError(f"physical PDF page {number} contradicts the English page range")


def pdf_lines(
    page: pymupdf.Page, note_size: float | None, gazette: bool
) -> tuple[list[Line], list[str]]:
    lines, notes = [], []
    last_note_y = None
    for block in page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]:
        for line in block.get("lines", []):
            spans = [span for span in line["spans"] if span["text"]]
            raw = "".join(span["text"] for span in spans).strip()
            bbox = tuple(round(value, 2) for value in line["bbox"])
            y = bbox[1]
            if not raw or re.fullmatch(r"[_\s]+", raw) or raw == "IndiaCode":
                continue
            if raw.isdecimal() and (y < 46 or y > page.rect.height * 0.90):
                continue
            if gazette and y < 52 and re.search(
                r"GAZETTE OF INDIA|PART II|भाग|राजपत्र|रािपत्र", raw, re.I
            ):
                continue
            size = max(span["size"] for span in spans if span["text"].strip())
            continuation = last_note_y is not None and 0 <= y - last_note_y < 22
            if note_size is not None and y > page.rect.height * 0.5 and (
                (size <= note_size and (continuation or NOTE_START.match(raw)))
                or (continuation and NOTE_START.match(raw) and y > page.rect.height * 0.88)
            ):
                notes.append(raw)
                last_note_y = y
                continue

            # Raised digits are source-note calls. Keep them in the source fragment.
            baseline = max(span["origin"][1] for span in spans if span["text"].strip())
            body = [
                span for span in spans
                if not (
                    span["text"].strip().isdigit()
                    and span["size"] <= 8.5
                    and span["origin"][1] < baseline - 1
                )
            ]
            text = "".join(span["text"] for span in body).strip()
            if text:
                lead = next(
                    (span for span in body if span["text"].strip(" []")), body[0]
                )
                lines.append(Line(text, page.number + 1, bool(lead["flags"] & 16), bbox, raw))
    return lines, notes


def extract_pdf(
    data: bytes, *, english_pages: tuple[int, int] | None = None,
    note_size: float | None = None, table_pages: range = range(0),
    max_pages: int | None = None,
) -> Extracted:
    if not data.startswith(b"%PDF-"):
        raise ExtractionError("missing PDF signature")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass or pdf.is_repaired or not len(pdf):
                raise ExtractionError("PDF is encrypted, structurally damaged or empty")
            if max_pages is not None and len(pdf) > max_pages:
                raise ExtractionError(f"PDF exceeds the {max_pages}-page upload limit")
            first, last = english_pages or (1, len(pdf))
            if not 1 <= first <= last <= len(pdf):
                raise ExtractionError("English page range is outside the physical PDF")
            if english_pages:
                verify_english_range(pdf, first, last)

            result = Extracted([], page_count=len(pdf), page_range=(first, last))
            for number in range(first, last + 1):
                page = pdf[number - 1]
                lines, notes = pdf_lines(page, note_size, english_pages is not None)
                if not lines:
                    raise ExtractionError(f"no extractable text on physical PDF page {number}")
                result.lines.extend(lines)
                if notes:
                    result.notes[number] = notes
                if number in table_pages:
                    tables = page.find_tables().tables
                    if tables:
                        result.tables[number] = [
                            {
                                "bbox": [round(value, 2) for value in table.bbox],
                                "rows": table.extract(),
                            }
                            for table in tables
                        ]
            return result
    except (RuntimeError, pymupdf.FileDataError) as error:
        raise ExtractionError(f"PDF extraction failed: {error}") from error


def extract_html(data: bytes) -> Extracted:
    if not re.search(rb"<(?:!doctype\s+html|html|body|main|article|section)\b", data, re.I):
        raise ExtractionError("unsupported HTML document")
    soup = BeautifulSoup(data, "html.parser")
    for node in soup.select(
        "script, style, nav, header, footer, aside, [role=navigation], #toc, .toc, "
        '[lang]:not([lang|="en"])'
    ):
        node.decompose()
    body = soup.find("main") or soup.find("article") or soup.body or soup
    lines = []
    tags = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "dt", "dd", "tr"}
    for element in body.find_all(tags):
        text = " ".join(
            str(node).strip() for node in element.find_all(string=True)
            if not any(tag.name in tags for tag in node.parents if tag is not element
                       and element in tag.parents)
        ).strip()
        if text:
            lines.append(Line(text, bold=True if element.name.startswith("h") else None))
    if not lines:
        raise ExtractionError("no extractable legal blocks in HTML")
    return Extracted(lines)


def read_unruled_schedule(
    lines: list[Line], headers: tuple[str, ...], column_starts: tuple[int, ...],
) -> dict:
    """Read unruled schedule tables whose columns are fixed in the source edition."""
    rows = []
    row = None
    start = next(
        (index for index, line in enumerate(lines) if re.fullmatch(r"S[lL]\.\s*No\.", line.text)),
        None,
    )
    if start is None:
        raise ExtractionError("unruled schedule has no serial-number column")
    by_page = {}
    for line in lines[start:]:
        if line.bbox and line.page is not None:
            by_page.setdefault(line.page, []).append(line)

    for page, page_lines in by_page.items():
        leaders = [
            (line, re.match(r"^\[?(\d+)\.\s*(.*)", line.text))
            for line in page_lines if line.bbox[0] < column_starts[0]
        ]
        leaders = [(line, marker) for line, marker in leaders if marker]
        buckets = [[] for _ in range(len(leaders) + 1)]
        for line in page_lines:
            bucket = sum(line.bbox[1] >= leader.bbox[1] - 4 for leader, _ in leaders)
            buckets[bucket].append(line)
        for index, bucket in enumerate(buckets):
            if index:
                leader, marker = leaders[index - 1]
                row = {"number": marker[1], "page_start": page, "page_end": page,
                       "cells": [[] for _ in headers]}
                rows.append(row)
                if marker[2]:
                    row["cells"][0].append(marker[2])
            if row is None:
                continue
            for line in bucket:
                if index and line is leaders[index - 1][0]:
                    continue
                column = sum(line.bbox[0] >= boundary for boundary in column_starts) - 1
                if column >= 0:
                    row["cells"][column].append(line.text)
                    row["page_end"] = page
    if not rows:
        raise ExtractionError("unruled schedule contains no table rows")
    for row in rows:
        row["cells"] = ["\n".join(cell) for cell in row["cells"]]
    return {"columns": list(headers), "rows": rows}
