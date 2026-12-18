"""Provision-level reciprocal rank fusion for the research retriever."""

from collections import defaultdict
from functools import lru_cache

from app.core.config import PROJECT_ROOT
from app.retrieval.semantic import MiniLM, SemanticSearch

RRF_K = 60


def fuse(lexical: list[str], semantic: list[str]) -> list[str]:
    scores: dict[str, float] = defaultdict(float)
    for ranking in (lexical, semantic):
        for rank, identifier in enumerate(dict.fromkeys(ranking), start=1):
            scores[identifier] += 1 / (RRF_K + rank)
    return sorted(scores, key=lambda identifier: -scores[identifier])


@lru_cache(maxsize=1)
def local_search() -> SemanticSearch:
    directory = PROJECT_ROOT / "data/processed"
    return SemanticSearch(directory / "semantic.npz", MiniLM(directory / "minilm"))
