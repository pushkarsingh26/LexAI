"""FTS5 keyword candidate ranking with exact legal identifiers kept first."""

import re
from collections import Counter

from sqlalchemy import select, text, tuple_
from sqlalchemy.orm import Session

from app.models.knowledge import Chunk, Document, Section
from app.retrieval.legal import Evidence, SCOPES, keywords
from app.retrieval.semantic import SemanticSearch, SemanticUnavailable

EXPLICIT = re.compile(
    r"\b(section|rule|sec\.|s\.|r\.)\s*[:\s]\s*(?:no\.?\s*)?(\d{1,3}[a-z]{0,2})\b|"
    r"§\s*(\d{1,3}[a-z]{0,2})\b", re.I,
)


def _answer_terms(concepts: str) -> set[str]:
    # Translate common wording into statutory vocabulary without changing retrieval ranks.
    aliases = {
        r"\bdigital signature\b": "electronic signature",
        r"\banother person(?:'s)?\b": "other person",
        r"\buses\b": "use",
        r"\bpermission\b": "consent",
        r"\bpersonal information\b": "personal data",
        r"\bprocess\b": "processing",
        r"\btechnical protections\b": "security safeguards",
        r"\bbreaches\b": "breach",
        r"\bimplement\b": "taking",
    }
    for pattern, replacement in aliases.items():
        concepts = re.sub(pattern, replacement, concepts, flags=re.I)
    return keywords(concepts) - {"someone", "offence", "their", "other", "person", "provide", "must"}


def _match_expression(terms: set[str]) -> str:
    # Only extracted alphanumeric tokens enter MATCH; SQLite binds the expression.
    return " OR ".join(f'"{word}"' for word in sorted(terms)[:32])


def retrieve_fts(
    session: Session, question: str, limit: int, max_chars: int,
    *, semantic: SemanticSearch | None = None,
) -> tuple[list[Evidence], bool]:
    if not question.strip() or limit <= 0 or max_chars <= 0:
        return [], False
    question = question[:1200]
    scopes = {key for key, pattern in SCOPES.items() if re.search(pattern, question, re.I)}
    concepts = EXPLICIT.sub("", question)
    for key, pattern in SCOPES.items():
        if re.search(rf"(?<![\w-]){re.escape(key)}(?=[:\s]|$)", question, re.I):
            scopes.add(key)
            concepts = re.sub(re.escape(key), "", concepts, flags=re.I)
        concepts = re.sub(pattern, "", concepts, flags=re.I)

    references = {
        ("rule" if kind.lower() in {"rule", "r."} else "section", (number or symbol).upper())
        for kind, number, symbol in EXPLICIT.findall(question)
    }
    bare = re.fullmatch(r"\s*(\d{1,3}[a-z]{0,2})[.?!\s]*", concepts, re.I) if not references else None
    if bare:
        references = {(kind, bare[1].upper()) for kind in ("section", "rule")}
        concepts = ""
    concepts = re.sub(r"\b(?:19|20)\d{2}\b", "", concepts)
    query = keywords(concepts)
    answer_terms = _answer_terms(concepts)
    match = _match_expression(query)
    exact = []
    if references:
        statement = select(Section).join(Document).where(
            (Document.verification_status == "verified") |
            ((Document.verification_status == "unverified") & (Document.legal_status == "user-uploaded")),
            tuple_(Section.provision_type, Section.provision_number).in_(references),
        )
        if scopes:
            statement = statement.where(Section.document_id.in_(scopes))
        exact = list(session.scalars(statement.order_by(Section.id)))
    exact_counts = Counter((row.provision_type, row.provision_number) for row in exact)

    ranked = []
    if match:
        rows = session.execute(text("""
            SELECT section_fts.section_id, sections.document_id
            FROM section_fts JOIN sections ON sections.id = section_fts.section_id
            WHERE section_fts MATCH :match
            ORDER BY bm25(section_fts, 0, 1, 3, 8, 1), section_fts.section_id
        """), {"match": match})
        ranked = [row.section_id for row in rows if not scopes or row.document_id in scopes]

    if semantic is not None and query:
        from app.retrieval.hybrid import fuse

        try:
            hits = semantic.search(session, question, 20, scopes=scopes, unique_provisions=True)
        except (SemanticUnavailable, ImportError):
            pass
        else:
            ranked = fuse(ranked[:20], [hit.section_id for hit in hits]) + ranked[20:]

    # Exact matches come first even if a keyword makes a different section more relevant.
    ids = list(dict.fromkeys([row.id for row in exact] + ranked))
    evidence, seen = [], set()
    for section_id in ids:
        section = session.get(Section, section_id)
        if section is None:
            continue
        document = session.get(Document, section.document_id)
        if document is None or (document.verification_status != "verified" and not (
            document.verification_status == "unverified" and document.legal_status == "user-uploaded")):
            continue
        chunk = _choose_chunk(session, section, _match_expression(answer_terms) or match, max_chars)
        if chunk is None:
            continue
        excerpt = _bounded_excerpt(chunk.text, answer_terms, max_chars)
        if section.id in seen:
            continue
        seen.add(section.id)
        evidence.append(Evidence(
            section.id, document.title, document.version, section.provision_type,
            section.provision_number, section.heading, chunk.page_start, chunk.page_end,
            document.download_url, document.sha256, document.legal_status,
            section.provenance.get("provision_status"), excerpt, chunk.id,
        ))
        if len(evidence) == limit:
            break
    if not evidence:
        return [], False
    # Preserve the strict gate for direct canonical-ID lookups and unsupported
    # proper-name qualifiers (a named jurisdiction or place can change the question).
    proper_names = set(re.findall(r"\b(?:in|on|at|from)\s+([A-Z][a-z]{2,})\b", concepts))
    if proper_names and not proper_names.issubset(set(re.findall(r"\b[A-Z][a-z]{2,}\b", " ".join(item.heading + " " + item.text for item in evidence)))):
        return evidence, False
    if references:
        visible = {(item.provision_type, item.provision_number) for item in evidence}
        if bare:
            return evidence, len(exact) == 1 and bool(visible & exact_counts.keys())
        matched = [item for item in evidence if (item.provision_type, item.provision_number) in references]
        return evidence, all(exact_counts[ref] == 1 and ref in visible for ref in references) and (
            not answer_terms or (answer_terms <= set().union(*(keywords(item.heading + " " + item.text) for item in matched))
                if any(key in question for key in SCOPES) else bool(answer_terms & set().union(*(keywords(item.heading + " " + item.text) for item in matched))))
        )

    # Require literal concept coverage in the actual excerpt sent to the provider.
    # All normalized concepts must appear together in a retrieved passage.
    supported = bool(answer_terms) and any(
        (len(answer_terms & keywords(item.heading + " " + item.text)) >= min(2, len(answer_terms))
         if scopes else answer_terms <= keywords(item.heading + " " + item.text)) for item in evidence
    )
    return evidence, supported


def selected_evidence_supported(question: str, evidence: list[Evidence]) -> bool:
    """Require each selected passage to match the question's references or concepts."""
    concepts = EXPLICIT.sub("", question)
    scoped = False
    for key, pattern in SCOPES.items():
        if re.search(pattern, question, re.I) or key in question:
            scoped = True
        concepts = re.sub(pattern, "", concepts, flags=re.I)
        concepts = concepts.replace(key, "")
    references = {
        ("rule" if kind.lower() in {"rule", "r."} else "section", (number or symbol).upper())
        for kind, number, symbol in EXPLICIT.findall(question)
    }
    bare = re.fullmatch(r"\s*(\d{1,3}[a-z]{0,2})[.?!\s]*", concepts, re.I)
    if bare and not references:
        return len(evidence) == 1 and evidence[0].provision_number == bare[1].upper()
    terms = _answer_terms(re.sub(r"\b(?:19|20)\d{2}\b", "", concepts))
    visible = {(item.provision_type, item.provision_number) for item in evidence}
    if references:
        if not references <= visible or not visible <= references:
            return False
        hits = set().union(*(keywords(item.heading + " " + item.text) for item in evidence))
        return not terms or bool(terms & hits)
    return bool(evidence and terms) and all(
        len(terms & keywords(item.heading + " " + item.text)) >= min(2, len(terms))
        if scoped else terms <= keywords(item.heading + " " + item.text)
        for item in evidence
    )


def _choose_chunk(session: Session, section: Section, match: str, max_chars: int) -> Chunk | None:
    whole = session.get(Chunk, f"{section.id}/full")
    if whole is not None and len(whole.text) <= max_chars:
        return whole
    if match:
        # For long provisions, search component bodies so matching titles cannot
        # displace the actual statutory passage.
        chunk_id = session.execute(text("""
            SELECT chunk_fts.chunk_id FROM chunk_fts
            JOIN chunks ON chunks.id = chunk_fts.chunk_id
            WHERE chunk_fts MATCH :match AND chunk_fts.section_id = :section
            ORDER BY length(chunks.text) > :max_chars,
                     bm25(chunk_fts, 0, 0, 0, 0, 0, 1), chunk_fts.chunk_id
            LIMIT 1
        """), {"match": f"body : ({match})", "section": section.id,
               "max_chars": max_chars}).scalar_one_or_none()
        if chunk_id is not None:
            return session.get(Chunk, chunk_id)
    return whole


def _bounded_excerpt(body: str, query: set[str], max_chars: int) -> str:
    if len(body) <= max_chars or not query:
        return body[:max_chars]
    pattern = r"\b(?:" + "|".join(sorted(map(re.escape, query))) + r")[a-z0-9]*\b"
    hit = re.search(pattern, body, re.I)
    start = max(0, hit.start() - max_chars // 4) if hit else 0
    start = min(start, len(body) - max_chars)
    return body[start:start + max_chars]
