"""Generate citation-ready records from the verified LexAI corpus."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ingestion.legal_parser import parse_document
from app.ingestion.legal_sources import ExtractionError, extract_html, extract_pdf
NOTE_SIZES = {"it-act-2000": 10, "dpdp-act-2023": 10, "it-rules-2021": 10.25}


def json_bytes(data) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def atomic_write(path: Path, data: bytes) -> None:
    with tempfile.NamedTemporaryFile(
        dir=path.parent, suffix=".tmp", delete=False
    ) as temporary:
        staged = Path(temporary.name)
        try:
            temporary.write(data)
            temporary.close()
            staged.replace(path)
        finally:
            temporary.close()
            staged.unlink(missing_ok=True)


def read_document(source: dict):
    path = (ROOT / source["local_path"]).resolve()
    if not path.is_relative_to(ROOT / "data/raw"):
        raise ExtractionError("source path is outside data/raw")
    if source["verification_status"] != "verified":
        raise ExtractionError("source registry entry is unverified")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != source["sha256"]:
        raise ExtractionError("source SHA-256 does not match the registry")

    if path.suffix.lower() in {".html", ".htm"}:
        return extract_html(data)
    if path.suffix.lower() != ".pdf":
        raise ExtractionError(f"unsupported source type {path.suffix}")
    english = source.get("english_pdf_pages")
    extracted = extract_pdf(
        data,
        english_pages=(english["first"], english["last"]) if english else None,
        note_size=NOTE_SIZES.get(source["document_id"]),
        table_pages=range(32, 42) if source["document_id"] == "dpdp-rules-2025" else range(0),
    )
    if extracted.page_count != source["page_count"]:
        raise ExtractionError("physical PDF page count does not match the registry")
    return extracted


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data/sources.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed")
    args = parser.parse_args()
    documents = json.loads(args.registry.read_text(encoding="utf-8"))["documents"]
    sources = [source for source in documents if source["corpus_role"] == "core"]
    if not sources or len({source["document_id"] for source in sources}) != len(sources):
        parser.error("expected unique core document identifiers")

    args.output.mkdir(parents=True, exist_ok=True)
    records, reports, notes = [], [], {}
    valid = True
    for source in sources:
        identifier = source["document_id"]
        try:
            extracted = read_document(source)
            parsed, report = parse_document(extracted, source)
            records.extend(parsed)
            notes[identifier] = extracted.notes
            reports.append(report)
            valid &= bool(parsed) and not any(
                report[key] for key in (
                    "duplicate_identifiers", "missing_identifiers", "unexpected_identifiers",
                    "malformed_provisions", "invalid_page_references",
                )
            )
            print(f"{identifier}: {len(parsed)} records, {len(report['warnings'])} warnings")
        except (ExtractionError, OSError, KeyError, TypeError) as error:
            valid = False
            reports.append({"document_id": identifier, "extraction_error": str(error)})
            print(f"{identifier}: {error}", file=sys.stderr)

    atomic_write(args.output / "parsing_report.json", json_bytes({
        "schema_version": 1, "status": "pass" if valid else "review",
        "documents_processed": sum("records" in report for report in reports),
        "records": len(records), "documents": reports,
    }))
    if valid:
        jsonl = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records)
        atomic_write(args.output / "provisions.jsonl", jsonl.encode("utf-8"))
        atomic_write(args.output / "source_notes.json", json_bytes(notes))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
