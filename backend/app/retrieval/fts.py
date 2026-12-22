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


# The indexed rules are made under their respective Acts. An unqualified
# section mentioned in a rule question is only expanded if the rule itself
# explicitly refers to that section of the Act.
PARENT_ACT = {
    "it-rules-2021": "it-act-2000",
    "dpdp-rules-2025": "dpdp-act-2023",
}


def _reference_plan(question: str) -> tuple[set[str], set[str]] | None:
    """Bind mixed references to compatible named instruments, without guessing."""
    refs = list(EXPLICIT.finditer(question))
    scopes = {
        key for key, pattern in SCOPES.items()
        if re.search(pattern, question, re.I) or key in question
    }
    if not scopes or not refs:
        return None
    if len(refs) < 2:
        return (set(), set()) if len(scopes) > 1 else None
    kinds = {("rule" if m[1] and m[1].lower() in {"rule", "r."} else "section")
             for m in refs}
    if len(scopes) == 1 and len(kinds) == 1:
        return None
    required, contextual = set(), set()
    for ref in refs:
        kind = "rule" if ref[1] and ref[1].lower() in {"rule", "r."} else "section"
        number = (ref[2] or ref[3]).upper()
        compatible = {key for key in scopes if ("rules" in key) == (kind == "rule")}
        # Explicit adjacent instrument qualifications resolve same-kind references.
        adjacent = set()
        for key in compatible:
            pattern = rf"(?:{SCOPES[key]}|{re.escape(key)})"
            if re.search(pattern + r"(?:\s+\d{4})?[:\s]*$", question[:ref.start()], re.I) or re.match(
                r"(?:\s*\([^)]*\))*\s+(?:of|under|in)\s+(?:the\s+)?" + pattern,
                question[ref.end():], re.I,
            ):
                adjacent.add(key)
        candidates = adjacent or compatible
        if len(candidates) == 1:
            required.add(f"{next(iter(candidates))}:{kind}:{number}")
        elif not candidates and kind == "section" and len(scopes) == 1:
            parent = PARENT_ACT.get(next(iter(scopes)))
            if parent is None:
                return set(), set()
            contextual.add(f"{parent}:{kind}:{number}")
        else:
            return set(), set()
    if {identifier.split(":")[0] for identifier in required} != scopes:
        return set(), set()
    return required, contextual


def _cites_parent(item: Evidence, target: str, question: str) -> bool:
    document, kind, number = target.split(":")
    source = item.section_id.split(":")[0]
    if kind != "section" or PARENT_ACT.get(source) != document:
        return False
    reference = rf"\bsection\s+{re.escape(number)}\b"
    qualifier = re.search(reference + r"\s*\((\d+)\)", question, re.I)
    target_pattern = reference + r"(?:\s*\([^)]+\))*\s+of\s+(?:the\s+)?Act\b"
    if qualifier:
        subsection = re.escape(qualifier[1])
        target_pattern = (
            rf"(?:sub-section\s*\({subsection}\)\s+of\s+{target_pattern}"
            rf"|{reference}\s*\({subsection}\)\s+of\s+(?:the\s+)?Act\b)"
        )
    return bool(re.search(target_pattern, item.text, re.I))


def _cross_terms(value: str) -> set[str]:
    value = re.sub(r"\b(?:withdrawal|withdrawing|withdraws|withdrawn)\b", "withdraw", value, flags=re.I)
    value = re.sub(r"\b(?:easy|easier|ease)\b", "ease", value, flags=re.I)
    value = re.sub(r"\b(?:liable|liability)\b", "liability", value, flags=re.I)
    value = re.sub(r"\b(?:protection|immunity|safe harbour|safe harbor|exemption)\b", "exemption", value, flags=re.I)
    value = re.sub(r"\b(?:non[- ]observance|non[- ]compliance|failure to comply|fails? to comply)\b", "non observance", value, flags=re.I)
    return _answer_terms(value) - {
        "text", "state", "states", "say", "says", "compare", "between", "both",
        "together", "be", "it", "effect", "regarding", "concerning", "contrast",
    }


def _cross_supported(question: str, evidence: list[Evidence], *, retrieval: bool) -> bool:
    plan = _reference_plan(question)
    if plan is None:
        return False
    required, contextual = plan
    visible = {item.section_id for item in evidence}
    if not required or not required <= visible:
        return False
    joint_question = bool(re.search(r"\b(?:compare|contrast|both|together)\b", question, re.I))
    if (retrieval or joint_question) and not contextual <= visible:
        return False
    if not retrieval and not visible <= required | contextual:
        return False
    primary = [item for item in evidence if item.section_id in required]
    if any(not any(_cites_parent(item, target, question) for item in primary) for target in contextual):
        return False
    concepts = EXPLICIT.sub("", question)
    concepts = re.sub(r"\s*\(\d+\)", "", concepts)
    for key, pattern in SCOPES.items():
        concepts = re.sub(pattern, "", concepts, flags=re.I).replace(key, "")
    concepts = re.sub(r"\b(?:19|20)\d{2}\b", "", concepts)
    terms = _cross_terms(concepts)
    coverage = [item for item in evidence if item.section_id in required | contextual] if joint_question else primary
    hits = set().union(*(_cross_terms(item.heading + " " + item.text) for item in coverage))
    # Applicability of a referenced parent provision is the operative subject
    # of a rule even where the rule does not repeat the parent's heading.
    if contextual and any(re.search(r"\bshall not be applicable\b", item.text, re.I) for item in primary):
        hits.update({"exemption", "lost"})
    return terms <= hits


def _multi_scope_supported(
    question: str, evidence: list[Evidence], scopes: set[str], *, retrieval: bool,
) -> bool:
    concepts = question
    for key, pattern in SCOPES.items():
        concepts = re.sub(pattern, "", concepts, flags=re.I).replace(key, "")
    terms = _cross_terms(re.sub(r"\b(?:19|20)\d{2}\b", "", concepts))
    hits_by_scope = {scope: set() for scope in scopes}
    for item in evidence:
        scope = item.section_id.split(":")[0]
        hits = terms & _cross_terms(item.heading + " " + item.text)
        if scope not in scopes or not hits:
            if not retrieval:
                return False
            continue
        hits_by_scope[scope].update(hits)
    return bool(terms) and all(hits_by_scope.values()) and terms <= set().union(*hits_by_scope.values())


def _definition_chunk(session: Session, section: Section, question: str, max_chars: int) -> Chunk | None:
    """Prefer an exact defined term in a bounded statutory component."""
    if not re.search(r"\b(?:mean|meaning|definition|define|defined|age|old|qualifies|counts as)\b", question, re.I) or re.search(
        r"\b(?:illustration|example)s?\b", question, re.I,
    ):
        return None
    matches = []
    for chunk in session.scalars(select(Chunk).where(
        Chunk.section_id == section.id, Chunk.kind.in_(("clause", "subsection", "definition")),
    )):
        if len(chunk.text) > max_chars:
            continue
        definition = re.search(r'[“"]([^”"]{1,100})[”"]\s+(?:shall\s+)?means?\b', chunk.text, re.I)
        if definition and re.search(r"\b" + re.escape(definition[1]) + r"\b", question, re.I):
            if re.search(r"\b(?:age|old)\b", question, re.I) and not re.search(
                r"\b(?:age|years?)\b", chunk.text, re.I,
            ):
                continue
            matches.append((definition[1].casefold(), chunk))
    if len({term for term, _ in matches}) != 1:
        return None
    return min((chunk for _, chunk in matches), key=lambda chunk: len(chunk.text))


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
    plan = _reference_plan(question)
    exact = []
    if references:
        statement = select(Section).join(Document).where(
            (Document.verification_status == "verified") |
            ((Document.verification_status == "unverified") & (Document.legal_status == "user-uploaded")),
            tuple_(Section.provision_type, Section.provision_number).in_(references),
        )
        if plan is not None:
            required, contextual = plan
            statement = statement.where(Section.id.in_(required | contextual))
        elif scopes:
            statement = statement.where(Section.document_id.in_(scopes))
        exact = list(session.scalars(statement.order_by(Section.id)))
        if plan is not None:
            exact.sort(key=lambda row: row.id not in required)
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
        chunk = _definition_chunk(session, section, question, max_chars)
        if chunk is None:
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
    if plan is not None:
        return evidence, _cross_supported(question, evidence, retrieval=True)
    if len(scopes) > 1 and not references:
        return evidence, _multi_scope_supported(question, evidence, scopes, retrieval=True)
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
    if _reference_plan(question) is not None:
        return _cross_supported(question, evidence, retrieval=False)
    scopes = {key for key, pattern in SCOPES.items()
              if re.search(pattern, question, re.I) or key in question}
    if len(scopes) > 1 and not references:
        return _multi_scope_supported(question, evidence, scopes, retrieval=False)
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
