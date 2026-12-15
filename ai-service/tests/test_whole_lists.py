"""Questions answered by one case of a list, or by an amount of something unnamed."""
from app.answer_policy import _answer_shape, _content_terms, _whole_list, select_evidence
from app.knowledge_graph.service import rest_of_section, text_query
from app.llm_client import LLM
from app.rag_service import _graph_head, _quoted, _whole_passages, _without_labels

LEAVE = (
    "Điều 13: Nghỉ Việc Riêng 1. Người lao động được nghỉ việc riêng mà vẫn hưởng nguyên lương "
    "trong những trường hợp sau: 1.1. Bản thân kết hôn: nghỉ 03 ngày; 1.2. Con đẻ, con nuôi kết hôn: "
    "nghỉ 01 ngày; 1.3. Bố đẻ, mẹ đẻ chết: nghỉ 03 ngày."
)


def test_a_line_of_a_list_comes_with_the_list():
    shown = _whole_list("1.2. Con đẻ, con nuôi kết hôn: nghỉ 01 ngày;", LEAVE)
    assert "hưởng nguyên lương" in shown
    assert "Bản thân kết hôn: nghỉ 03 ngày" in shown
    assert "Bố đẻ, mẹ đẻ chết" in shown


def test_an_opening_line_comes_with_what_it_opens():
    text = "Vi phạm bị xử lý theo các hình thức sau: a) Khiển trách; b) Sa thải."
    assert _whole_list("Vi phạm bị xử lý theo các hình thức sau:", text) == text


def test_an_ordinary_sentence_stays_as_it_was():
    text = "Công ty có trụ sở tại Hà Nội. Công ty có con dấu riêng."
    assert _whole_list("Công ty có con dấu riêng.", text) == "Công ty có con dấu riêng."


def test_a_wedding_is_not_the_stopword_hon():
    assert "hon" in _content_terms("nghỉ kết hôn")
    assert "hon" not in _content_terms("nhiều hơn")
    assert '"ket hon"' in text_query("Nghỉ kết hôn mấy ngày?")


def test_amounts_of_things_no_list_names():
    night = "Người lao động làm việc vào ban đêm được trả thêm ít nhất bằng 30% tiền lương."
    assert _answer_shape("Làm việc ban đêm được trả thêm bao nhiêu?", night)
    assert _answer_shape("Làm việc ban đêm được trả thêm bao nhiêu phần trăm?", night) == "ratio"
    # On the topic, but no amount in it; an amount, but not on the topic.
    assert not _answer_shape("Làm việc ban đêm được trả thêm bao nhiêu?", "Người làm việc ban đêm được trả thêm.")
    assert not _answer_shape("Làm việc ban đêm được trả thêm bao nhiêu phần trăm?", "Cổ đông sở hữu 65% cổ phần.")


def test_an_unnamed_amount_needs_a_model_to_read_it():
    text = "Người lao động làm việc vào ban đêm được trả thêm ít nhất bằng 30% tiền lương."
    hits = [{"chunk_id": "a", "content": text, "score": 1.0, "metadata": {}}]
    question = "Làm việc ban đêm được trả thêm bao nhiêu?"
    assert not select_evidence(question, hits, 3, None, use_reranker=False)
    assert select_evidence(question, hits, 3, None, use_reranker=False, allow_semantic=True)


def test_word_matches_of_the_graph_are_scored_too():
    hits = [{"chunk_id": f"e{i}", "graph_via": "entity"} for i in range(5)]
    hits += [{"chunk_id": f"t{i}", "graph_via": "text"} for i in range(5)]
    assert _graph_head(hits, 2) == ["e0", "e1", "t0", "t1"]


class Neighbours:
    def next_to_chunks(self, chunk_ids, ahead):
        assert chunk_ids == ["a"]
        return [{"of": "a", "step": 1, "chunk_id": "b", "content": "Bước 7: đúc kết.", "page_start": 24, "page_end": 24,
                 "amended_note": None}]


def test_a_neighbour_is_cited_at_its_own_page():
    hit = {"chunk_id": "a", "content": "Bước 1", "score": 1.0, "metadata": {"title": "Cẩm nang", "page_start": 21}}
    (found,) = rest_of_section([hit], store=Neighbours())
    assert found["chunk_id"] == "b"
    assert found["metadata"] == {"title": "Cẩm nang", "page_start": 24, "page_end": 24, "amended_note": None}


def test_the_model_reads_whole_passages(monkeypatch):
    read_on = []
    monkeypatch.setattr("app.rag_service.rest_of_section", lambda hits, ahead: read_on.append(ahead) or [])
    (hit,) = _whole_passages("Kết hôn được nghỉ mấy ngày?", [{"chunk_id": "a", "content": LEAVE, "answer_window": "1.2."}])
    _whole_passages("Các bước xử lý khiếu nại?", [hit])
    assert read_on == [2, 6]
    assert LEAVE in hit["llm_text"] and hit["answer_window"] == "1.2."


def test_a_quoted_list_goes_on_in_the_next_passage():
    opening = "Người vi phạm bị xử lý theo các hình thức sau: Khiển trách bằng miệng;"
    rest = {"chunk_id": "b", "content": "Sa thải.", "next_to": ("a", 1)}
    other = {"chunk_id": "c", "content": "Khác.", "answer_window": "Khác."}
    hits = [{"chunk_id": "a", "content": opening, "answer_window": opening}, other, rest]
    assert _quoted(hits, 2) == [0, 2, 1]
    hits[0]["content"] += " Sa thải. Hết điều."
    assert _quoted(hits, 2) == [0, 1]


def test_source_labels_do_not_stay_in_the_answer():
    assert _without_labels("Nghỉ 03 ngày [1].\nLoại nguồn: Quy định nội bộ (bắt buộc)") == "Nghỉ 03 ngày [1]."


def test_the_article_on_weddings_is_evidence():
    hits = [{"chunk_id": "a", "content": LEAVE, "score": 1.0, "metadata": {"authority": "noi_bo_bat_buoc"}}]
    (found,) = select_evidence("Nhân viên nghỉ kết hôn được mấy ngày?", hits, 3, None, use_reranker=False)
    assert "Bản thân kết hôn: nghỉ 03 ngày" in found["answer_window"]


class Reader:
    """A retriever and reranker that find one passage with the given score."""
    enabled = True

    def __init__(self, score):
        self.score, self.reranker = score, self

    def score_pairs(self, query, windows):
        return [self.score] * len(windows)


def ask_without_models(monkeypatch, score):
    from app.rag_service import RAGService

    def down(*args, **kwargs):
        raise RuntimeError("429")

    hit = {"chunk_id": "a", "content": LEAVE, "score": 1.0, "metadata": {"title": "Nội quy", "sensitivity": "noi_bo"}}
    service = RAGService(retriever=Reader(score))
    monkeypatch.setattr(service, "retrieve_hits", lambda *args, **kwargs: ([hit], [hit], []))
    monkeypatch.setattr("app.rag_service.chat_completion", down)
    monkeypatch.setattr("app.rag_service.rest_of_section", lambda hits, ahead: [])
    monkeypatch.setattr("app.rag_service.document_scope.resolve", lambda question: None)
    monkeypatch.setattr("app.rag_service.resolve_llm", lambda: LLM(client=None, model="m", provider="local"))
    monkeypatch.setattr("app.rag_service.llm_policy.restrict", lambda llm, sensitivity: llm)
    return service.ask("Nhân viên nghỉ kết hôn được mấy ngày?")


def test_without_models_the_rule_is_quoted_and_not_kept(monkeypatch):
    response = ask_without_models(monkeypatch, score=2.0)
    assert "Bản thân kết hôn: nghỉ 03 ngày" in response.answer
    assert response.citations and not response.cacheable


def test_models_out_of_reach_is_not_reported_as_nothing_found(monkeypatch):
    response = ask_without_models(monkeypatch, score=-3.0)  # only a model may decide on it
    assert "quá tải" in response.answer and "chưa tìm thấy" not in response.answer
    assert not response.citations
