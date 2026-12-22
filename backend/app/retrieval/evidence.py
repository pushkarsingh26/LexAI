"""Conservative prioritization of complete, responsive statutory passages."""

import re
from dataclasses import replace

from sqlalchemy.orm import Session

from app.retrieval.fts import EXPLICIT
from app.retrieval.legal import Evidence, SCOPES, keywords
from app.services.knowledge import list_chunks


def relevance_terms(value: str) -> set[str]:
    # Normalize ordinary inflections and common legal paraphrases for overlap.
    aliases = {
        r"\b(?:withdrawal|withdrawing|withdraws|withdrawn|revoke|revoking|revocation)\b": "withdraw",
        r"\b(?:easy|easier|ease|effortless)\b": "ease",
        r"\b(?:granting|granted|grant|giving|given|give)\b": "grant",
        r"\b(?:retain|retaining|retention|retained|keep|keeping)\b": "retain",
        r"\b(?:erase|erasing|erasure|delete|deletion|deleted)\b": "erase",
        r"\b(?:filing|filed|file|lodging|lodge|lodged)\b": "file",
        r"\b(?:decision|decided|deciding|determination)\b": "decision",
        r"\b(?:appeals|appellate|appealing)\b": "appeal",
        r"\b(?:conducted|conducting|conduct)\b": "conduct",
        r"\b(?:digital|online|electronic|electronically)\b": "digital",
        r"\b(?:permission|consenting)\b": "consent",
        r"\b(?:receiving|received|receipt)\b": "receipt",
    }
    value = value.lower()
    for pattern, substitute in aliases.items():
        value = re.sub(pattern, substitute, value)
    return keywords(value) - {
        "despite", "relative", "compared", "indexed", "statutory", "must",
        "such", "her", "same", "thereof", "proces", "procedure", "be", "it", "after",
    }


def operative_terms(body: str) -> set[str]:
    return relevance_terms(re.split(
        r"(?im)^\s*Illustrations?\s*\.", body, maxsplit=1,
    )[0])


def scoped_terms(question: str) -> set[str]:
    for key, pattern in SCOPES.items():
        question = re.sub(pattern, "", question, flags=re.I).replace(key, "")
    return relevance_terms(question)


def prioritize_evidence(
    session: Session, question: str, evidence: list[Evidence], max_chars: int,
) -> list[Evidence]:
    """Narrow only when complete operative text has a clear lexical advantage.

    Keep the original candidate set for ambiguous, broad or explicit-ID questions.
    Never trim an operative subsection to fit the character budget.
    """
    scopes = [key for key, pattern in SCOPES.items() if re.search(pattern, question, re.I)]
    if EXPLICIT.search(question) or len(scopes) != 1 or re.search(
        r"\b(?:illustration|example)s?\b", question, re.I,
    ):
        return evidence
    terms = scoped_terms(question)
    if len(terms) < 3:
        return evidence

    ranked = []
    for item in evidence:
        chunks = list_chunks(session, item.section_id)
        operative = [
            chunk for chunk in chunks
            if chunk.kind == "subsection" and len(chunk.text) <= max_chars
        ]
        # Score the bodies rather than headings or illustrative examples.
        # Parent subsections keep the introductory text and nested conditions.
        candidates = operative or [
            chunk for chunk in chunks
            if chunk.kind == "provision" and len(chunk.text) <= max_chars
        ]
        if not candidates:
            continue
        best = max(candidates, key=lambda chunk: (
            len(terms & operative_terms(chunk.text)), -len(chunk.text),
        ))
        score = len(terms & operative_terms(best.text))
        ranked.append((score, item, best, chunks))

    ranked.sort(key=lambda entry: -entry[0])
    if not ranked:
        return evidence
    score, item, best, chunks = ranked[0]
    runner_up = ranked[1][0] if len(ranked) > 1 else 0
    if score < 3 or score <= runner_up or score != len(terms):
        return evidence

    # A separate right establishing eligibility may qualify a request-based
    # obligation. Keep the complete short provision in that circumstance.
    qualifications = [
        chunk for chunk in chunks
        if chunk.kind in {"subsection", "proviso", "exception", "explanation"}
        and not (best.text_start <= chunk.text_start and chunk.text_end <= best.text_end)
        and (
            re.search(r"\b(?:shall not be applicable|shall not apply|exempt(?:ion|ed)?)\b", chunk.text, re.I)
            or (
                chunk.text_start < best.text_start
                and re.search(r"\bshall have the right\b", chunk.text, re.I)
                and len(terms & relevance_terms(chunk.text)) >= 2
            )
        )
    ]
    if qualifications:
        whole = next((chunk for chunk in chunks if chunk.kind == "provision"
                      and len(chunk.text) <= max_chars), None)
        if whole is None:
            return evidence
        best = whole

    return [replace(item, text=best.text, chunk_id=best.id,
                    page_start=best.page_start, page_end=best.page_end)]
