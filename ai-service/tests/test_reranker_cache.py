"""The cross-encoder is called only for (query, passage) pairs it has not scored."""
from app import reranker_service


class CountingEncoder:
    def __init__(self, model_name, **kwargs):
        self.calls = []

    def predict(self, pairs, batch_size=32, show_progress_bar=False):
        self.calls.append(list(pairs))
        return [float(len(passage)) for _, passage in pairs]


def make_service(monkeypatch):
    monkeypatch.setattr(reranker_service, "CrossEncoder", CountingEncoder)
    service = reranker_service.RerankerService("fake")
    service.model.calls.clear()  # drop the warm-up call
    return service


def test_second_pass_reuses_scores(monkeypatch):
    service = make_service(monkeypatch)
    assert service.score_pairs("q", ["ab", "abc"]) == [2.0, 3.0]
    assert service.score_pairs("q", ["abc", "abcd", "ab"]) == [3.0, 4.0, 2.0]
    assert service.model.calls == [[("q", "ab"), ("q", "abc")], [("q", "abcd")]]


def test_scores_depend_on_the_query(monkeypatch):
    service = make_service(monkeypatch)
    service.score_pairs("q1", ["ab"])
    service.score_pairs("q2", ["ab"])
    assert len(service.model.calls) == 2


def test_rerank_shares_the_cache_and_sorts(monkeypatch):
    service = make_service(monkeypatch)
    hits = service.rerank("q", [{"content": "a"}, {"content": "abc"}])
    assert [hit["rerank_score"] for hit in hits] == [3.0, 1.0]
    assert service.score_pairs("q", ["abc"]) == [3.0]
    assert len(service.model.calls) == 1


def test_cache_is_bounded(monkeypatch):
    monkeypatch.setattr(reranker_service, "CACHE_SIZE", 2)
    service = make_service(monkeypatch)
    service.score_pairs("q", ["a", "ab", "abc"])
    assert len(service._cache) == 2
    service.score_pairs("q", ["a"])  # evicted -> scored again
    assert service.model.calls[-1] == [("q", "a")]
