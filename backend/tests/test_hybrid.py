from app.retrieval.fts import retrieve_fts
from app.retrieval.hybrid import fuse
from app.retrieval.semantic import SemanticHit, SemanticUnavailable
from app.ingestion.store_corpus import import_corpus
from test_knowledge import corpus, database, PROVISION_ID


class UnavailableSearch:
    def search(self, *args, **kwargs):
        raise SemanticUnavailable("offline")


class RepeatedHits:
    def search(self, session, question, top_k, **kwargs):
        return [SemanticHit(f"{PROVISION_ID}/full", PROVISION_ID, 1.0)] * 3


def test_rrf_scores_and_deduplicates():
    assert fuse(["a", "b", "c"], ["b", "b", "d", "a"]) == ["b", "a", "d", "c"]


def test_hybrid_fallback_and_exact_priority(database, corpus):
    import_corpus(database, *corpus)
    with database.sessions() as session:
        question = "section 66C Exact"
        baseline = retrieve_fts(session, question, 4, 3200)
        assert retrieve_fts(session, question, 4, 3200, semantic=UnavailableSearch()) == baseline
        items, supported = retrieve_fts(session, question, 4, 3200, semantic=RepeatedHits())
        assert supported and items[0].section_id == PROVISION_ID
        assert len({item.section_id for item in items}) == len(items)
        _, supported = retrieve_fts(session, "section 999 Exact", 4, 3200, semantic=RepeatedHits())
        assert not supported

