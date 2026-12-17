"""Download or verify the official PDFs described in data/sources.json."""

import argparse
import hashlib
import json
import re
import tempfile
import time
import unicodedata
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

import httpx2
from pypdf import PdfReader
from pypdf.errors import PyPdfError

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/sources.json"
RAW = ROOT / "data/raw"
OFFICIAL_DOMAINS = ("gov.in", "nic.in")
MAX_BYTES = 32 * 1024 * 1024
MAX_ATTEMPTS = 3


class InvalidSource(ValueError):
    pass


def check_official_url(url: str) -> None:
    parts = urlsplit(url)
    host = parts.hostname or ""
    if (
        parts.scheme != "https"
        or parts.username is not None
        or parts.password is not None
        or parts.port not in (None, 443)
        or not host.endswith(tuple("." + domain for domain in OFFICIAL_DOMAINS))
    ):
        raise InvalidSource("expected an official government HTTPS URL")


def normalized(text: str) -> str:
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def inspect_pdf(content: bytes, source: dict) -> dict:
    if not content.startswith(b"%PDF-") or b"%%EOF" not in content[-4096:]:
        raise InvalidSource("missing PDF signature or end marker")
    try:
        pdf = PdfReader(BytesIO(content))
        if pdf.is_encrypted:
            raise InvalidSource("PDF is encrypted")
        pages = len(pdf.pages)
        samples = source["identity_pages"]
        if not pages or not samples or any(not 1 <= page <= pages for page in samples):
            raise InvalidSource("identity sample is outside the PDF")
        text = normalized(" ".join(pdf.pages[page - 1].extract_text() for page in samples))
    except (PyPdfError, OSError, IndexError, KeyError, TypeError) as error:
        raise InvalidSource(f"unreadable PDF: {error}") from error

    for marker in source["identity_markers"]:
        if normalized(marker) not in text:
            raise InvalidSource(f"identity marker missing: {marker}")
    if not source["identity_markers"]:
        raise InvalidSource("no identity markers configured")

    digest = hashlib.sha256(content).hexdigest()
    if source["sha256"] and digest != source["sha256"]:
        raise InvalidSource("SHA-256 differs from the registry; review upstream changes manually")
    if source["file_size_bytes"] not in (None, len(content)):
        raise InvalidSource("file size differs from the registry")
    if source["page_count"] not in (None, pages):
        raise InvalidSource("page count differs from the registry")
    return {"sha256": digest, "file_size_bytes": len(content), "page_count": pages}


def fetch_once(client: httpx2.Client, url: str) -> tuple[bytes, str]:
    deadline = time.monotonic() + 45
    for _ in range(5):
        check_official_url(url)
        with client.stream("GET", url, follow_redirects=False) as response:
            if response.is_redirect:
                request = response.next_request
                if request is None:
                    raise InvalidSource(f"missing redirect location at {url}")
                url = str(request.url)
                continue
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").lower()
            if "html" in content_type:
                raise InvalidSource(f"expected PDF, received {content_type} at {url}")
            content = bytearray()
            for chunk in response.iter_bytes():
                if time.monotonic() > deadline:
                    raise InvalidSource(f"download exceeded its time budget at {url}")
                if len(content) + len(chunk) > MAX_BYTES:
                    raise InvalidSource(f"download exceeded {MAX_BYTES} bytes at {url}")
                content.extend(chunk)
            return bytes(content), str(response.url)
    raise InvalidSource(f"too many redirects at {url}")


def download(client: httpx2.Client, url: str) -> tuple[bytes, str]:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return fetch_once(client, url)
        except httpx2.HTTPStatusError as error:
            if attempt == MAX_ATTEMPTS or not 500 <= error.response.status_code <= 599:
                raise
        except httpx2.TransportError:
            if attempt == MAX_ATTEMPTS:
                raise
        time.sleep(attempt)
    raise AssertionError("unreachable")


def atomic_write(path: Path, content: bytes) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(content)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def verify_existing(path: Path, source: dict) -> dict:
    if not source["sha256"] or not source["retrieved_at"]:
        raise InvalidSource("missing registered checksum or provenance")
    if path.stat().st_size > MAX_BYTES:
        raise InvalidSource("local PDF exceeds size limit")
    return inspect_pdf(path.read_bytes(), source)


def process_source(client: httpx2.Client, source: dict, seen: set[str], check_only: bool) -> str:
    path = (ROOT / source["local_path"]).resolve()
    if path.parent != RAW.resolve() or path.suffix.lower() != ".pdf":
        raise InvalidSource("local path must be a PDF directly under data/raw")

    if path.exists() or check_only:
        try:
            metadata = verify_existing(path, source)
        except (OSError, InvalidSource):
            if check_only:
                raise
        else:
            if metadata["sha256"] in seen:
                raise InvalidSource("duplicate SHA-256")
            seen.add(metadata["sha256"])
            return "verified existing"

    content, final_url = download(client, source["download_url"])
    metadata = inspect_pdf(content, source)
    if metadata["sha256"] in seen:
        raise InvalidSource("duplicate SHA-256")

    atomic_write(path, content)
    source.update(metadata, retrieved_at=datetime.now(UTC).isoformat(), resolved_download_url=final_url)
    seen.add(metadata["sha256"])
    return "downloaded"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify locally without writing or downloading")
    args = parser.parse_args()

    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    documents = registry["documents"]
    ids = {doc["document_id"] for doc in documents}
    paths = {str((ROOT / doc["local_path"]).resolve()).casefold() for doc in documents}
    if len(ids) != len(documents) or len(paths) != len(documents):
        parser.error("duplicate document ID or local path in registry")
    if any(set(doc["related_document_ids"]) - ids for doc in documents):
        parser.error("unknown related document ID")

    seen: set[str] = set()
    failures = 0
    with httpx2.Client(timeout=httpx2.Timeout(12, connect=8), headers={"Accept": "application/pdf"}) as client:
        for source in documents:
            try:
                check_official_url(source["source_url"])
                check_official_url(source["download_url"])
                result = process_source(client, source, seen, args.check)
            except (httpx2.HTTPError, OSError, InvalidSource) as error:
                failures += 1
                if not args.check:
                    source.update(verification_status="unverified", last_error=str(error))
                print(f"{source['document_id']}: FAIL {source['download_url']} ({error})")
            else:
                if not args.check:
                    source["verification_status"] = "verified"
                    source.pop("last_error", None)
                print(f"{source['document_id']}: {result} ({source['page_count']} pages)")
    if not args.check:
        serialized = (json.dumps(registry, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        if serialized != REGISTRY.read_bytes():
            atomic_write(REGISTRY, serialized)
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
