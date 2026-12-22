import math
import re
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import Section
from app.services.knowledge import get_document, list_chunks

REFERENCES = re.compile(r"\b(section|rule)\s+(\d{1,3}[a-z]{0,2})\b", re.I)
SCOPES = {
    "it-act-2000": r"\b(?:information technology act|it act|ita 2000)\b",
    "dpdp-act-2023": r"\b(?:digital personal data protection act|dpdp act)\b",
    "dpdp-rules-2025": r"\b(?:digital personal data protection rules|dpdp rules?)\b",
    "it-rules-2021": r"\b(?:intermediary guidelines|it intermediary rules?|it rules?|digital media ethics code)\b",
}
STOP = set(
    "what when where who how why which is are was were do does can could should would shall may "
    "the an a this that these those in to of on by for as from with about under and or me my your "
    "tell explain provide give please act rule rules section sections law legal india indian say "
    "says according provision provisions".split()
)


def keywords(text: str) -> set[str]:
    words = set(re.findall(r"[a-z][a-z0-9]+", text.lower())) - STOP
    return {word.removesuffix("s") if len(word) > 4 else word for word in words}


@dataclass(frozen=True)
class Evidence:
    section_id: str
    document_title: str
    document_version: str
    provision_type: str
    provision_number: str
    heading: str
    page_start: int | None
    page_end: int | None
    source_url: str
    source_sha256: str
    legal_status: str
    provision_status: str | None
    text: str
    chunk_id: str


def retrieve_lexical(session: Session, question: str, limit: int, max_chars: int) -> tuple[list[Evidence], bool]:
    scopes = {doc for doc, pattern in SCOPES.items() if re.search(pattern, question, re.I)}
    references = {(kind.lower(), number.upper()) for kind, number in REFERENCES.findall(question)}
    concepts = REFERENCES.sub("", question)
    for pattern in SCOPES.values():
        concepts = re.sub(pattern, "", concepts, flags=re.I)
    query = keywords(concepts)
    statement = select(
        Section.id, Section.document_id, Section.provision_type, Section.provision_number,
        Section.heading, Section.text, Section.provenance["provision_status"].as_string().label("provision_status"),
    )
    if scopes:
        statement = statement.where(Section.document_id.in_(scopes))
    candidates = []
    frequencies: Counter[str] = Counter()
    for row in session.execute(statement):
        title_hits = query & keywords(row.heading)
        body_hits = query & keywords(row.text)
        frequencies.update(body_hits | title_hits)
        candidates.append((row, title_hits, body_hits))

    weights = {word: 1 + math.log((len(candidates) + 1) / (count + 1))
               for word, count in frequencies.items()}
    ranked = []
    for row, title_hits, body_hits in candidates:
        exact = (row.provision_type, row.provision_number) in references
        score = 4 * sum(weights[word] for word in title_hits) + sum(weights[word] for word in body_hits)
        if exact or score > 0:
            ranked.append((exact, score, len(title_hits), len(body_hits | title_hits), row))
    ranked.sort(key=lambda item: (not item[0], -item[1], item[-1].id))
    evidence = []
    documents = {}
    seen: set[str] = set()
    for _exact, _score, _title, _hits, row in ranked[:limit]:
        chunks = list_chunks(session, row.id)
        if not chunks:
            continue
        document = documents.get(row.document_id)
        if document is None:
            document = get_document(session, row.document_id)
            documents[row.document_id] = document
        chunk = max(chunks, key=lambda part: (
            part.kind == "provision" and len(part.text) <= max_chars,
            len(keywords(part.text[:max_chars]) & query),
            len(part.text) <= max_chars, -len(part.text),
        ))
        excerpt = chunk.text[:max_chars]
        if excerpt in seen or document is None:
            continue
        seen.add(excerpt)
        evidence.append(Evidence(
            row.id, document.title, document.version, row.provision_type, row.provision_number,
            row.heading, chunk.page_start, chunk.page_end, document.download_url, document.sha256,
            document.legal_status, row.provision_status, excerpt, chunk.id,
        ))
    exact_found = any(
        (item.provision_type, item.provision_number) in references for item in evidence
    )
    keyword_supported = bool(ranked and query) and (
        ranked[0][2] >= min(2, len(query)) or ranked[0][3] >= max(2, math.ceil(len(query) * 0.6))
    )
    return evidence, bool(evidence) and (exact_found if references else keyword_supported)


def retrieve(session: Session, question: str, limit: int, max_chars: int) -> tuple[list[Evidence], bool]:
    from app.retrieval.fts import retrieve_fts

    from app.retrieval.hybrid import local_search

    return retrieve_fts(session, question, limit, max_chars, semantic=local_search())
