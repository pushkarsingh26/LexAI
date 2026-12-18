import numpy as np
import pytest
from sqlalchemy import text

from app.ingestion.store_corpus import import_corpus
from app.retrieval.legal import retrieve
from app.retrieval.semantic import (
    DIMENSIONS, MiniLM, SemanticSearch, SemanticUnavailable, build_index, load_index,
)
from test_knowledge import corpus, database


class FakeEncoder:
    def __init__(self):
        self.calls = 0

    def encode(self, sentences):
        self.calls += len(sentences)
        rows = np.zeros((len(sentences), DIMENSIONS), dtype=np.float32)
        for index, sentence in enumerate(sentences):
            rows[index, 0 if "Exact" in sentence else 1] = 1
        return rows


def test_index_reuse_search_and_staleness(database, corpus, tmp_path):
    import_corpus(database, *corpus)
    encoder = FakeEncoder()
    path = tmp_path / "index.npz"
    with database.sessions() as session:
        assert build_index(session, path, encoder, 2)["embedded"] == 3
        assert encoder.calls == 3
        assert build_index(session, path, encoder)["embedded"] == 0
        assert encoder.calls == 3
        metadata, vectors = load_index(path)
        assert len(metadata["chunks"]) == 3
        assert np.allclose(np.linalg.norm(vectors, axis=1), 1)
        hits = SemanticSearch(path, encoder).search(session, "Exact", 2)
        assert len(hits) == 2 and hits[0].score == pytest.approx(1)
        session.execute(text("UPDATE chunks SET text = 'Modified' WHERE id=:id"),
                        {"id": hits[0].chunk_id})
        with pytest.raises(SemanticUnavailable, match="stale"):
            SemanticSearch(path, encoder).search(session, "Exact")
        assert build_index(session, path, encoder)["embedded"] == 1


def test_missing_model_index_does_not_disable_keyword_retrieval(database, corpus, tmp_path):
    import_corpus(database, *corpus)
    with database.sessions() as session:
        with pytest.raises(SemanticUnavailable, match="index missing"):
            SemanticSearch(tmp_path / "missing.npz", MiniLM(tmp_path)).search(session, "Exact")
        with pytest.raises(SemanticUnavailable, match="model unavailable"):
            MiniLM(tmp_path).encode(["Exact"])
        assert retrieve(session, "section 66C", 4, 3200)[1]
