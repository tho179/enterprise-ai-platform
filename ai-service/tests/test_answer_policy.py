"""Answer policy by question type, with and without the corpus-tuned rules."""
from unittest.mock import patch

import pytest

from app.answer_policy import _answer_shape, _list_windows, count_wording, select_evidence
from app.config import settings
from app.rag_service import RAGService


@pytest.fixture
def generic_only():
    with patch.object(settings, "ANSWER_DOMAIN_RULES", False):
        yield


class FakeReranker:
    enabled = True

    def __init__(self, score=5.0):
        self.score = score

    def score_pairs(self, query, texts):
        return [self.score for _ in texts]


def hit(chunk_id, content, score=0.8):
    return {"chunk_id": chunk_id, "content": content, "score": score, "metadata": {}}


@pytest.mark.parametrize(
    "question, passage, expected",
    [
        ("Hội đồng có bao nhiêu thành viên?", "Hội đồng có 05 thành viên chính thức.", "count"),
        ("Hội đồng quản trị có bao nhiêu người?", "Hội đồng Quản trị có từ 03 đến 11 thành viên.", "count"),
        ("Công ty có bao nhiêu chi nhánh?", "Công ty hiện có 12 chi nhánh trên toàn quốc.", "count"),
        ("Thời gian thử việc tối đa là bao lâu?", "Thời gian thử việc không quá 60 ngày.", "time"),
        ("Tỷ lệ đóng góp của cổ đông là bao nhiêu?", "Cổ đông góp tỷ lệ 35% vốn.", "ratio"),
        ("Điều 12 quy định gì?", "Điều 12. Quyền của nhân viên.", "article"),
    ],
)
def test_shape_accepts_matching_passage_without_domain_rules(generic_only, question, passage, expected):
    assert _answer_shape(question, passage) == expected


@pytest.mark.parametrize(
    "question, passage",
    [
        ("Công ty có bao nhiêu chi nhánh?", "Chi nhánh phải báo cáo định kỳ."),
        ("Điều 12 quy định gì?", "Điều 13. Quyền của nhân viên."),
        ("Tỷ lệ đóng góp của cổ đông là bao nhiêu?", "Cổ đông có quyền dự họp."),
    ],
)
def test_shape_rejects_wrong_kind_of_information(generic_only, question, passage):
    assert _answer_shape(question, passage) is None


def test_how_to_passage_of_short_vietnamese_words_is_accepted(generic_only):
    # No query word reaches 4 letters in the passage ("plugin" is not in it),
    # but "mẫu chữ" and "chữ ký" are: two shared word pairs.
    question = "Làm thế nào để tạo mới mẫu chữ ký PDF trong plugin ký số?"
    passage = "Tạo mới mẫu chữ ký như thế nào? Bước 1: Từ danh sách mẫu chữ ký chọn Tạo mẫu mới."
    assert _answer_shape(question, passage) == "default"


def test_one_shared_word_pair_is_not_enough(generic_only):
    assert _answer_shape("Giá pizza hải sản là gì?", "Bảng giá: Hải Sản 120, Gà 90.") is None


def test_word_value_alone_is_not_a_monetary_question(generic_only):
    passage = "Giá trị cốt lõi của công ty là chính trực và trách nhiệm với khách hàng."
    assert _answer_shape("Giá trị cốt lõi của công ty là gì?", passage) == "default"


def test_monetary_value_question_still_needs_a_figure(generic_only):
    question = "Giá trị hợp đồng tối thiểu là bao nhiêu?"
    assert _answer_shape(question, "Hợp đồng phải được lập thành văn bản.") is None


def test_domain_rule_only_applies_when_enabled():
    question = "Công ty có thể cho vay không?"
    passage = "Công ty được cho vay theo hạn mức phải được báo cáo."
    with patch.object(settings, "ANSWER_DOMAIN_RULES", True):
        assert _answer_shape(question, passage) is None


def test_list_window_starts_at_topic_without_hardcoded_heading():
    content = "Phần mở đầu giới thiệu chung. " * 30 + (
        "Tiêu chí đánh giá đối tác gồm: năng lực, giá cả, tiến độ."
    )
    windows = list(_list_windows("Tiêu chí đánh giá đối tác gồm những gì?", content))
    assert windows and windows[0].startswith("Tiêu chí đánh giá đối tác")


def test_select_evidence_refuses_when_topic_is_absent():
    hits = [hit("c1", "Điều lệ quy định cơ cấu tổ chức của công ty.")]
    assert select_evidence("Cách làm bánh pizza hải sản?", hits, 3, FakeReranker()) == []


def test_select_evidence_keeps_answer_window():
    hits = [hit("c1", "Hội đồng Quản trị có từ 03 đến 11 thành viên. Nội dung khác.")]
    selected = select_evidence("Hội đồng Quản trị có bao nhiêu thành viên?", hits, 3, FakeReranker())
    assert [item["chunk_id"] for item in selected] == ["c1"]
    assert "03 đến 11" in selected[0]["answer_window"]


def test_select_evidence_applies_the_rerank_gate_to_open_questions(generic_only):
    hits = [hit("c1", "Chính sách bảo mật mật khẩu áp dụng cho toàn thể nhân viên công ty.")]
    question = "Chính sách bảo mật mật khẩu áp dụng thế nào?"
    assert select_evidence(question, hits, 3, FakeReranker(score=5.0))
    assert select_evidence(question, hits, 3, FakeReranker(score=-20.0)) == []


class _Retriever:
    class embedding:
        @staticmethod
        def embed_query(query):
            return [0.0]

    class reranker:
        enabled = False

    def search(self, **kwargs):
        return [hit("c1", "Hội đồng Quản trị có từ 03 đến 11 thành viên.")]


class _Completions:
    def __init__(self, replies):
        self.replies = list(replies)

    def create(self, **kwargs):
        reply = self.replies.pop(0)
        message = type("M", (), {"content": reply})
        return type("R", (), {"choices": [type("C", (), {"message": message})]})


def _llm(replies):
    from app.llm_client import LLM

    chat = type("Chat", (), {"completions": _Completions(replies)})
    # An approved provider for internal documents (app/llm_policy.py); the policy
    # itself is tested in test_governance.py.
    return LLM(client=type("Client", (), {"chat": chat}), model="fake", provider="groq")


QUESTION = "Hội đồng Quản trị có bao nhiêu thành viên?"


def _ask(replies):
    service = RAGService(retriever=_Retriever())
    with patch("app.rag_service.resolve_llm", return_value=_llm(replies)):
        return service.ask(QUESTION, retrieval_mode="flat_rag", use_reranker=False)


def test_verified_answer_is_returned():
    response = _ask(["Có từ 03 đến 11 thành viên [1].", '{"supported": true}'])
    assert response.answer.startswith("Có từ 03")
    assert response.verified is True
    assert response.model_used == "fake"
    assert "llm_generate" in response.timings_ms


def test_rejected_answer_falls_back_to_the_verbatim_excerpt():
    response = _ask(["Có đúng 99 thành viên [1].", '{"supported": false}'])
    assert "99" not in response.answer
    assert "03 đến 11" in response.answer
    assert response.verified is False
    assert response.citations


def test_llm_refusal_drops_citations():
    response = _ask(["Dựa trên tài liệu, tôi chưa tìm thấy thông tin để trả lời."])
    assert response.citations == []


def test_refusal_leaves_no_marker_pointing_at_a_source_not_shown():
    response = _ask(["Tôi chưa tìm thấy thông tin để trả lời [7]."])
    assert response.citations == []
    assert "[7]" not in response.answer


def test_partial_answer_keeps_the_sources_it_names():
    response = _ask(["Chưa tìm thấy quy định riêng cho câu hỏi này; Hội đồng Quản trị có từ 03 đến 11 thành viên [1].",
                     '{"supported": true}'])
    assert [citation.index for citation in response.citations] == [1]
    assert "[1]" in response.answer


def test_unreadable_verdict_keeps_answer_as_unverified():
    response = _ask(["Có từ 03 đến 11 thành viên [1].", "không rõ"])
    assert response.answer.startswith("Có từ 03")
    assert response.verified is None


def test_empty_llm_reply_uses_the_verbatim_excerpt():
    response = _ask([""])
    assert "03 đến 11" in response.answer
    assert response.model_used == "fake-fallback"
    assert response.citations


def test_date_in_question_anchors_the_passage(generic_only):
    question = "sự kiện nào diễn ra vào 4/1996?"
    timeline = "1996 - 2000 4/1996: Masan đã thành lập một Công ty tại Nga để nhập khẩu thực phẩm."
    assert _answer_shape(question, timeline) == "anchor"
    # Same year, other month: no anchor, and too little overlap otherwise.
    assert _answer_shape(question, "6/1996: Thành lập Công ty Việt Tiến.") is None


def test_date_anchor_does_not_match_inside_a_longer_date(generic_only):
    assert _answer_shape("Điều gì xảy ra vào 6/2015?", "10/6/2015: Niêm yết cổ phiếu.") != "anchor"
    assert _answer_shape("Điều gì xảy ra vào 10/6/2015?", "10/6/2015: Niêm yết cổ phiếu.") == "anchor"


class ScoreByText(FakeReranker):
    def __init__(self, scores):
        self.scores = scores

    def score_pairs(self, query, texts):
        return [next((s for key, s in self.scores.items() if key in text), -10.0) for text in texts]


def test_anchored_passage_is_selected_over_title_overlap(generic_only):
    hits = [
        hit("intro", "Giới thiệu chung Chúng Tôi Là Ai? Masan Consumer là một công ty sự kiện diễn ra."),
        hit("timeline", "1996 - 2000 4/1996: Masan đã thành lập một Công ty tại Nga."),
    ]
    reranker = ScoreByText({"Giới thiệu": -1.0, "4/1996": 2.0})
    selected = select_evidence("sự kiện nào diễn ra vào 4/1996?", hits, top_k=3, reranker=reranker)
    assert [h["chunk_id"] for h in selected] == ["timeline"]


def test_anchored_passage_still_needs_the_gate(generic_only):
    hits = [hit("timeline", "1996 - 2000 4/1996: Masan đã thành lập một Công ty tại Nga.")]
    selected = select_evidence("sự kiện nào diễn ra vào 4/1996?", hits, top_k=3, reranker=FakeReranker(score=-5.0))
    assert selected == []


def test_timeline_is_scored_from_the_asked_date(generic_only):
    timeline = (
        "1996 - 2000 5/2000: Thành lập Công ty Minh Việt chuyên thương mại và phân phối. "
        "6/2002: Mở rộng sang ngành gia vị và nước chấm trên toàn quốc. "
        "8/2003: Ra mắt thương hiệu nước tương CHIN-SU tại thị trường Việt Nam."
    )
    seen = []

    class Recording(FakeReranker):
        def score_pairs(self, query, texts):
            seen.extend(texts)
            return [2.0 if text.startswith("8/2003") else -3.0 for text in texts]

    selected = select_evidence("sự kiện nào diễn ra vào 8/2003?", [hit("t", timeline)], top_k=3, reranker=Recording())
    assert any(text.startswith("8/2003") for text in seen)
    assert selected and selected[0]["answer_window"].startswith("8/2003")


def test_web_timeline_without_punctuation_gets_a_window_at_the_date(generic_only):
    page = (
        "5/2000: Thành lập Công ty Minh Việt, chuyên thương mại và xuất nhập khẩu\n\n2003\n\n2003\n\n"
        "8/2003: Công ty Việt Tiến sáp nhập vào Công ty Minh Việt\n\n12/2008: Đổi tên thành Masan Consumer"
    )

    class StartsAtDate(FakeReranker):
        def score_pairs(self, query, texts):
            return [2.0 if text.startswith("8/2003") else -3.0 for text in texts]

    selected = select_evidence("sự kiện nào diễn ra vào 8/2003?", [hit("t", page)], top_k=3, reranker=StartsAtDate())
    assert selected and selected[0]["answer_window"].startswith("8/2003: Công ty Việt Tiến")


def test_exact_date_uses_the_anchor_gate(generic_only):
    hits = [hit("timeline", "1996 - 2000 4/1996: Masan đã thành lập một Công ty tại Nga.")]
    question = "sự kiện nào diễn ra vào 4/1996?"
    assert select_evidence(question, hits, top_k=3, reranker=FakeReranker(score=-3.0))
    with patch.object(settings, "ANCHOR_GATE", settings.RERANK_GATE):
        assert select_evidence(question, hits, top_k=3, reranker=FakeReranker(score=-3.0)) == []


def test_article_question_prefers_the_chunk_inside_that_article(generic_only):
    mention = hit("dieu5", "Cổ đông có các quyền quy định tại Điều 11 của Điều lệ này.")
    mention["metadata"] = {"section_path": ["Điều 5. Vốn điều lệ, cổ phần"]}
    body = hit("dieu11", "d. Yêu cầu triệu tập họp Đại Hội đồng Cổ đông khi Hội đồng Quản trị vi phạm.")
    body["metadata"] = {"section_path": ["Chương III", "Điều 11. Quyền của Cổ đông"]}
    selected = select_evidence(
        "Điều 11 (Quyền của Cổ đông) quy định những gì?", [mention, body], top_k=3, reranker=FakeReranker(score=1.0)
    )
    assert [h["chunk_id"] for h in selected] == ["dieu11"]


def test_table_of_contents_line_does_not_answer_for_the_article(generic_only):
    heading = "Điều 31. Người phụ trách quản trị Công ty và Thư ký Công ty"
    contents = hit("contents", heading + ".... 32")
    contents["metadata"] = {"section_path": [heading]}
    body = hit("body", "1. Hội đồng Quản trị phải bổ nhiệm ít nhất một người phụ trách quản trị Công ty.")
    body["metadata"] = {"section_path": [heading]}
    selected = select_evidence(f"{heading} quy định những gì?", [contents, body], 3, FakeReranker())
    assert [item["chunk_id"] for item in selected] == ["body"]


def test_low_scored_ocr_text_of_the_asked_article_still_answers(generic_only):
    mention = hit("dieu5", "Các quyền và nghĩa vụ kèm theo cổ phần quy định tại Điều 11.")
    mention["metadata"] = {"section_path": ["Điều 5. Vốn điều lệ"]}
    body = hit("dieu11", "q. d. Yêu cầu triệu tập họp Đại Hội đồng Cỗ đông khi Hội đẳng Quản trị vỉ phạm.")
    body["metadata"] = {"section_path": ["Điều 11. Quyên của Cô đông"]}
    reranker = ScoreByText({"Vốn": 1.3, "kèm theo": 1.3, "triệu tập": -3.0})
    selected = select_evidence("Điều 11 (Quyền của Cổ đông) quy định những gì?", [mention, body], top_k=3, reranker=reranker)
    assert [h["chunk_id"] for h in selected] == ["dieu11"]


def test_clause_reference_does_not_pin_the_article(generic_only):
    referenced = hit("dieu11", "3. Cổ đông sở hữu từ 5% tổng số cổ phần có các quyền sau.")
    referenced["metadata"] = {"section_path": ["Điều 11. Quyền của Cổ đông"]}
    answer = hit("dieu16", "Cổ đông theo khoản 3 Điều 11 có quyền kiến nghị vấn đề đưa vào chương trình họp.")
    answer["metadata"] = {"section_path": ["Điều 16. Triệu tập họp Đại Hội đồng Cổ đông"]}
    reranker = ScoreByText({"5%": -1.0, "kiến nghị": 2.0})
    selected = select_evidence(
        "Cổ đông theo khoản 3 Điều 11 có quyền gì đối với chương trình họp?", [referenced, answer], top_k=3, reranker=reranker
    )
    assert selected[0]["chunk_id"] == "dieu16"


def test_ocr_misread_article_number_ends_the_previous_article():
    from app.answer_policy import _section_article

    def path(*parts):
        return {"metadata": {"section_path": list(parts)}}

    assert _section_article(path("Chương VI", "Điều 11. Quyên của Cô đông", "Điều l3 của Điều lệ này.")) == "13"
    assert _section_article(path("Chương VI", "Điều 11. Quyên của Cô đông", "Điều lệ này và Luật doanh nghiệp.")) == "11"
    assert _section_article(path("Trang 4")) is None


def test_asked_time_unit_must_be_the_unit_in_the_passage(generic_only):
    question = "nhân viên được nghỉ phép năm bao nhiêu ngày?"
    assert _answer_shape(question, "2.1. 12 ngày làm việc đối với Người lao động trong điều kiện bình thường") == "time"
    assert _answer_shape(question, "Người lao động có đủ 12 tháng làm việc cho Công ty thì được nghỉ hằng năm như sau:") is None


def test_near_duplicate_windows_do_not_crowd_out_the_answer(generic_only):
    chunk = (
        "2. Người lao động có đủ 12 tháng làm việc thì được nghỉ hằng năm như sau: "
        "2.1. 12 ngày làm việc đối với Người lao động bình thường; "
        "2.2. 14 ngày làm việc đối với lao động chưa thành niên, số ngày nghỉ hằng năm; "
        "2.3. 16 ngày làm việc đối với nghề nặng nhọc, số ngày nghỉ hằng năm tăng."
    )
    seen = []

    class Recording(FakeReranker):
        def score_pairs(self, query, texts):
            seen.extend(texts)
            return [3.0 if "12 ngày" in text else 1.0 for text in texts]

    selected = select_evidence("nhân viên được nghỉ phép năm bao nhiêu ngày?", [hit("c", chunk)], top_k=3, reranker=Recording())
    assert any("12 ngày" in text for text in seen)
    assert "12 ngày" in selected[0]["answer_window"]


def _from(document, content, title="", authority="noi_bo_bat_buoc"):
    return {"chunk_id": f"{document}-c", "content": content, "score": 0.8,
            "metadata": {"document_id": document, "title": title or document, "authority": authority}}


BOARD = [
    _from("quy-che-hdqt", "Số lượng thành viên Hội đồng Quản trị từ 03 đến 11 người."),
    _from("dieu-le-2026", "Hội đồng Quản trị gồm ít nhất 03 thành viên và nhiều nhất 11 thành viên."),
    _from("quy-trinh", "Hội đồng kỷ luật có bao nhiêu thành viên thì lập biên bản với 07 thành viên."),
    _from("luat-dn", "Hội đồng quản trị có từ 03 đến 11 thành viên theo Điều lệ công ty.",
          "Luật Doanh nghiệp số 59/2020/QH14", "tham_khao_ngoai"),
    _from("giao-trinh", "Hội đồng quản trị thường có 3 đến 12 thành viên.", "Giáo trình quản trị", "tham_khao_ngoai"),
]
BOARD_SCORES = ScoreByText({"từ 03 đến 11 người": 5.0, "ít nhất 03": 4.5, "Hội đồng kỷ luật": 0.5,
                            "theo Điều lệ công ty": 4.0, "thường có 3": 4.2})


def test_every_company_document_stating_the_rule_is_cited(generic_only):
    question = "Hội đồng Quản trị có bao nhiêu thành viên?"
    selected = select_evidence(question, BOARD, 3, BOARD_SCORES)
    # The disciplinary board scores far lower, the law and the textbook step back.
    assert [item["metadata"]["document_id"] for item in selected] == ["quy-che-hdqt", "dieu-le-2026"]


def test_a_document_repeating_the_statement_counts_under_any_heading(generic_only):
    hits = [
        _from("quy-che", "Hội đồng Quản trị có từ 03 đến 11 thành viên."),
        _from("dieu-le", "Điều 26. Thành phần, ứng cử, đề cử thành viên 1. Hội đồng Quản trị có từ 03 đến 11 thành viên."),
        _from("quy-trinh", "Hội đồng kỷ luật gồm 07 thành viên do Tổng Giám đốc chỉ định."),
    ]
    scores = ScoreByText({"Điều 26": 5.0, "từ 03 đến 11": 8.5, "Hội đồng kỷ luật": 5.0})
    selected = select_evidence("Hội đồng Quản trị có bao nhiêu thành viên?", hits, 3, scores)
    assert [item["metadata"]["document_id"] for item in selected] == ["quy-che", "dieu-le"]


def test_one_source_per_answer_when_asked_for(generic_only, monkeypatch):
    monkeypatch.setattr(settings, "ANSWER_SOURCES", 1)
    assert len(select_evidence("Hội đồng Quản trị có bao nhiêu thành viên?", BOARD, 3, BOARD_SCORES)) == 1


def test_the_law_is_further_reading_the_textbook_is_not(generic_only):
    references = []
    select_evidence("Hội đồng Quản trị có bao nhiêu thành viên?", BOARD, 3, BOARD_SCORES, references=references)
    assert [item["metadata"]["document_id"] for item in references] == ["luat-dn"]


def test_external_only_answers_have_no_further_reading(generic_only):
    references = []
    selected = select_evidence("Hội đồng Quản trị có bao nhiêu thành viên?", BOARD[3:], 3, BOARD_SCORES,
                               references=references)
    assert selected and references == []


def test_only_citations_the_answer_uses_are_kept():
    from app.rag_service import _referenced
    from app.schemas import CitationItem

    citations = [
        CitationItem(index=i, chunk_id=f"c{i}", score=1.0, pages="Trang 1", snippet="x", section_path=[])
        for i in (1, 2, 3)
    ]
    assert [c.chunk_id for c in _referenced("12 ngày làm việc [2].", citations)] == ["c2"]
    assert [c.chunk_id for c in _referenced("Theo [1] và [3].", citations)] == ["c1", "c3"]
    assert len(_referenced("Không có số trích dẫn.", citations)) == 3


def test_llm_reader_gets_the_whole_chunk_when_two_windows_qualify(generic_only):
    # Five sentences: no single 1-4 sentence window covers the chunk.
    chunk = (
        "1. Nguyên tắc chung về nghỉ hằng năm. "
        "2.1. 12 ngày làm việc đối với Người lao động bình thường; "
        "Công ty khuyến khích nghỉ phép để tái tạo sức lao động. "
        "Việc sắp xếp do Công ty phê duyệt theo đơn đăng ký. "
        "2.2. 14 ngày làm việc đối với lao động chưa thành niên, số ngày nghỉ hằng năm."
    )
    question = "nhân viên được nghỉ phép năm bao nhiêu ngày?"
    extractive = select_evidence(question, [hit("c", chunk)], top_k=3, reranker=FakeReranker(score=1.0))
    assert extractive[0]["answer_window"] != chunk
    for_llm = select_evidence(question, [hit("c", chunk)], top_k=3, reranker=FakeReranker(score=1.0), min_evidence=5)
    assert len(for_llm) == 1 and for_llm[0]["answer_window"] == chunk


def test_semantic_chunks_need_the_llm_rescue_to_skip_word_checks(generic_only):
    late = hit("tre", "3. Chấp hành không đúng quy định thời gian làm việc (đi trễ, về sớm) từ 03 lần trở lên.")
    late["similarity"] = 0.945
    question = "đi làm muộn bị xử lý ra sao?"
    assert select_evidence(question, [late], top_k=3, reranker=FakeReranker(score=-3.0)) == []
    rescued = select_evidence(
        question, [late], top_k=3, reranker=FakeReranker(score=-3.0), gate=-5.0, allow_semantic=True
    )
    assert [h["chunk_id"] for h in rescued] == ["tre"]


class ScoredReranker:
    """Cross-encoder stand-in: score by a word the window contains."""
    enabled = True

    def __init__(self, scores, default=-6.0):
        self.scores, self.default = scores, default

    def score_pairs(self, query, texts):
        return [next((s for word, s in self.scores.items() if word in text), self.default) for text in texts]


def section_hit(chunk_id, title, content):
    return {"chunk_id": chunk_id, "content": content, "score": 1.0,
            "metadata": {"section_path": ["1. GIẢI PHÁP KÝ SỐ", title]}}


def test_a_section_named_by_the_question_is_evidence_despite_a_low_rerank(generic_only):
    hits = [
        section_hit("c2", "1.3. Các chức năng chính của vSign-web",
                    "Các chức năng chính của vSign-web gồm ký số web-form, ký số tài liệu PDF."),
        section_hit("c3", "1.4. Các chuẩn đáp ứng",
                    "Các chuẩn đáp ứng: X509 v3, RFC3280, SHA-256, PKCS#7, PAdES."),
    ]
    # The listed names share no word with the question: the cross-encoder
    # scores them below the ordinary gate (-1.5), above the structural one (-4).
    reranker = ScoredReranker({"X509": -3.0, "web-form": -1.9})
    selected = select_evidence("vSign-web đáp ứng những chuẩn nào?", hits, 3, reranker)
    assert [item["chunk_id"] for item in selected][:1] == ["c3"]


def test_without_structural_evidence_a_weak_best_window_still_refuses(generic_only):
    hits = [section_hit("c2", "1.3. Các chức năng chính của vSign-web",
                        "Các chức năng chính của vSign-web gồm ký số web-form.")]
    assert select_evidence("vSign-web hỗ trợ những trình duyệt nào?", hits, 3,
                           ScoredReranker({"web-form": -1.9})) == []


def test_bilingual_titles_match_on_their_vietnamese_half(generic_only):
    hit = {"chunk_id": "c63", "score": 1.0,
           "content": "Người dùng có trách nhiệm bảo vệ Mật khẩu của mình. Không được chia sẻ bí mật chứng thực.",
           "metadata": {"section_path": ["ĐIỀU 4 QUY ĐỊNH VỀ QUẢN LÝ TRUY CẬP", "3. Mật khẩu/ Passwords"]}}
    selected = select_evidence("Quy định về quản lý mật khẩu của nhân viên gồm những yêu cầu gì?", [hit], 3,
                               ScoredReranker({"Mật khẩu": -2.9}))
    assert [item["chunk_id"] for item in selected] == ["c63"]


def labelled_hit(chunk_id, content, authority):
    return {"chunk_id": chunk_id, "content": content, "score": 1.0,
            "metadata": {"section_path": ["Điều 5"], "authority": authority}}


def test_an_internal_procedure_answers_before_an_external_code(generic_only):
    hits = [
        labelled_hit("undp", "Tiêu chí lựa chọn nhà cung cấp gồm uy tín, giá cả và chất lượng.", "tham_khao_ngoai"),
        labelled_hit("noi_bo", "Tiêu chí đánh giá nhà cung cấp gồm năng lực, giá cả, tiến độ.", "noi_bo_bat_buoc"),
    ]
    reranker = ScoredReranker({"uy tín": 2.0, "năng lực": 0.5})
    selected = select_evidence("Tiêu chí đánh giá nhà cung cấp gồm những gì?", hits, 3, reranker)
    assert [item["chunk_id"] for item in selected] == ["noi_bo"]


def test_an_external_only_answer_needs_stronger_evidence(generic_only):
    hits = [labelled_hit("undp", "Nội dung tối thiểu của chính sách bảo hành bao gồm thời hạn và phạm vi.",
                         "tham_khao_ngoai")]
    question = "Chính sách bảo hành xe máy điện như thế nào?"
    # -1.39 clears the ordinary gate (-1.5) but not the external one (-1.0).
    assert select_evidence(question, hits, 3, ScoredReranker({"bảo hành": -1.39})) == []
    assert [item["chunk_id"] for item in select_evidence(question, hits, 3, ScoredReranker({"bảo hành": -0.2}))] == ["undp"]


@pytest.mark.parametrize(
    "question, expected",
    [
        ("hội đồng quản trị có mấy người", "hội đồng quản trị có bao nhiêu người"),
        ("Họp mấy lần một năm?", "Họp bao nhiêu lần một năm?"),
        ("hoi dong quan tri co may nguoi", "hoi dong quan tri co bao nhieu nguoi"),
        # "máy", "some" and "which weekday" are not questions about a number.
        ("Máy tính công ty cấp có mang về được không?", "Máy tính công ty cấp có mang về được không?"),
        ("may tinh cap cho nhan vien", "may tinh cap cho nhan vien"),
        ("Mấy ngày nay VPN hỏng", "Mấy ngày nay VPN hỏng"),
        ("Mấy quy định này áp dụng cho ai?", "Mấy quy định này áp dụng cho ai?"),
        ("Họp vào thứ mấy?", "Họp vào thứ mấy?"),
        # A duration keeps its wording.
        ("Nghỉ phép năm mấy ngày?", "Nghỉ phép năm mấy ngày?"),
        ("Nhiệm kỳ mấy năm?", "Nhiệm kỳ mấy năm?"),
    ],
)
def test_count_wording(question, expected):
    assert count_wording(question) == expected


def test_the_frame_words_are_taken_off_a_question_to_find_its_topic():
    from app.answer_policy import topic_of

    assert topic_of("nội quy về chính sách thưởng") == "thưởng"
    assert topic_of("Quy định về thưởng?") == "thưởng"
    assert topic_of("Chế độ thai sản của công ty là gì?") == "thai sản"
    # Nothing framed, or a document's own title: no second search.
    assert topic_of("thưởng tết") is None
    assert topic_of("chính sách") is None
    assert topic_of("Nội quy lao động quy định giờ làm việc thế nào?") is None
    assert topic_of("Quy chế hoạt động HĐQT quy định gì?") is None


def test_the_answer_may_run_long_enough_not_to_be_cut(monkeypatch):
    from app.config import settings

    sent = {}
    real = _Completions.create

    def create(self, **kwargs):
        sent.setdefault("max_tokens", kwargs.get("max_tokens"))
        return real(self, **kwargs)

    monkeypatch.setattr(_Completions, "create", create)
    _ask(["Có từ 03 đến 11 thành viên [1].", '{"supported": true}'])
    assert sent["max_tokens"] == settings.LLM_ANSWER_MAX_TOKENS >= 1000


def test_the_system_prompt_keeps_the_conditions_of_one_item_to_that_item():
    from app.rag_service import SYSTEM_PROMPT

    assert "chỉ thuộc mục đó, không gán sang mục khác" in SYSTEM_PROMPT


BONUS = "Điều 12: Thưởng 1. Thưởng lương tháng 13: trả ít nhất 01 tuần trước Tết Nguyên Đán."


def _ask_framed(monkeypatch, verdict):
    """A framed question the gate refuses; its topic alone finds the clause."""
    from app import rag_service

    searched, judged = [], []
    clause = {"chunk_id": "bonus", "content": BONUS, "score": 1.0,
              "metadata": {"title": "Thỏa ước lao động tập thể", "sensitivity": "noi_bo"}}
    other = {"chunk_id": "policy", "content": "Chính sách an ninh thông tin.", "score": 1.0, "metadata": {}}

    def retrieve(query, **kwargs):
        searched.append(query)
        return ([clause] if query == "thưởng" else [other]), [], []

    def select(query, hits, **kwargs):
        judged.append((query, kwargs.get("gate")))
        return [hit for hit in hits if hit["chunk_id"] == "bonus" and kwargs.get("gate") is not None]

    service = RAGService(retriever=_Retriever())
    monkeypatch.setattr(service, "retrieve_hits", retrieve)
    monkeypatch.setattr(rag_service, "select_evidence", select)
    monkeypatch.setattr(rag_service, "rest_of_section", lambda hits, ahead: [])
    monkeypatch.setattr(rag_service.document_scope, "resolve", lambda question: None)
    monkeypatch.setattr(rag_service.llm_policy, "restrict", lambda llm, sensitivity: llm)
    with patch("app.rag_service.resolve_llm", return_value=_llm(["Trả ít nhất 01 tuần trước Tết [1].", verdict])):
        response = service.ask("nội quy về chính sách thưởng")
    return response, searched, judged


def test_a_framed_question_is_searched_again_for_its_topic(monkeypatch):
    response, searched, judged = _ask_framed(monkeypatch, '{"supported": true}')
    assert searched == ["nội quy về chính sách thưởng", "thưởng"]
    assert judged[1][0] == "thưởng" and judged[1][1] is not None  # the rescue gate
    assert response.answer.startswith("Trả ít nhất 01 tuần")
    assert [c.chunk_id for c in response.citations] == ["bonus"]
    assert response.model_used.endswith("-rescue")


def test_the_topic_answer_still_needs_the_verifier(monkeypatch):
    response, _, _ = _ask_framed(monkeypatch, '{"supported": false}')
    assert response.citations == []
    assert "chưa tìm thấy" in response.answer.casefold()


def test_a_topic_answer_that_found_nothing_shows_no_sources(monkeypatch):
    from app import rag_service

    service = RAGService(retriever=_Retriever())
    clause = {"chunk_id": "board", "content": "Hội đồng Quản trị phát hành cổ phiếu.", "score": 1.0, "metadata": {}}
    monkeypatch.setattr(service, "retrieve_hits", lambda query, **kwargs: ([clause], [], []))
    monkeypatch.setattr(rag_service, "select_evidence",
                        lambda query, hits, **kwargs: hits if kwargs.get("gate") is not None else [])
    monkeypatch.setattr(rag_service, "rest_of_section", lambda hits, ahead: [])
    monkeypatch.setattr(rag_service.document_scope, "resolve", lambda question: None)
    monkeypatch.setattr(rag_service.llm_policy, "restrict", lambda llm, sensitivity: llm)
    reply = "Tôi chưa tìm thấy giá cổ phiếu Apple; tài liệu chỉ nói về Hội đồng Quản trị [1]."
    with patch("app.rag_service.resolve_llm", return_value=_llm([reply, '{"supported": true}'])):
        response = service.ask("quy định về giá cổ phiếu Apple hôm nay")
    assert response.citations == []
    assert "[1]" not in response.answer and "chưa tìm thấy" in response.answer


ALLOWANCES = ("Điều 10: Các Khoản Hỗ Trợ Và Phụ Cấp. Người sử dụng lao động sẽ xem xét các khoản hỗ trợ "
              "và/hoặc phụ cấp cho từng cá nhân: Phụ cấp kiêm nhiệm, Phụ cấp trách nhiệm, Phụ cấp độc hại.")


def test_a_short_topic_found_whole_is_evidence_for_the_llm_rescue_only():
    from app.answer_policy import _names_the_topic

    assert _names_the_topic("phụ cấp", ALLOWANCES)
    assert not _names_the_topic("pizza hải sản", "Thùng carton mì nấu Hải Sản 30 gói")
    hits = [hit("c24", ALLOWANCES)]
    assert select_evidence("phụ cấp", hits, 3, FakeReranker(score=-3.0)) == []
    rescued = select_evidence("phụ cấp", hits, 3, FakeReranker(score=-3.0), gate=-5.0, allow_semantic=True)
    assert [h["chunk_id"] for h in rescued] == ["c24"]


def _labelled(chunk_id, text, authority, title):
    return {"chunk_id": chunk_id, "content": text, "score": 1.0,
            "metadata": {"authority": authority, "title": title, "document_id": title}}


LAW = _labelled("blld-c174", "Điều 139. Nghỉ thai sản: lao động nữ được nghỉ trước và sau khi sinh con 06 tháng.",
                "tham_khao_ngoai", "Bộ luật Lao động")
RULE = _labelled("nq-15", "Điều 15: lao động nữ sinh con được nghỉ hưởng chế độ thai sản 06 tháng.",
                 "noi_bo_bat_buoc", "Nội quy lao động")


def _ask_with(monkeypatch, question, select, replies, retrieve=None):
    from app import rag_service

    service = RAGService(retriever=_Retriever())
    monkeypatch.setattr(service, "retrieve_hits", retrieve or (lambda query, **kwargs: ([LAW, RULE], [], [])))
    monkeypatch.setattr(rag_service, "select_evidence", select)
    monkeypatch.setattr(rag_service, "rest_of_section", lambda hits, ahead: [])
    monkeypatch.setattr(rag_service.document_scope, "resolve", lambda question: None)
    monkeypatch.setattr(rag_service.llm_policy, "restrict", lambda llm, sensitivity: llm)
    with patch("app.rag_service.resolve_llm", return_value=_llm(replies)):
        return service.ask(question)


def _law_clears_the_gate(query, hits, **kwargs):
    if kwargs.get("gate") is None:
        return [{**h, "answer_window": h["content"]} for h in hits if h["chunk_id"] == "blld-c174"]
    return [{**h, "answer_window": h["content"]} for h in hits if h["metadata"]["authority"] != "tham_khao_ngoai"]


def test_the_company_rule_under_the_gate_answers_before_the_law(monkeypatch):
    response = _ask_with(monkeypatch, "chế độ thai sản", _law_clears_the_gate,
                         ["Lao động nữ sinh con được nghỉ 06 tháng [1].", '{"supported": true}'])
    assert [c.chunk_id for c in response.citations] == ["nq-15"]
    assert response.model_used.endswith("-rescue")


def test_an_outside_handbook_asked_by_name_still_answers_from_itself(monkeypatch):
    # The internal passages are read first, the external one stays: a model that
    # finds nothing internal on "37signals" answers from the handbook.
    response = _ask_with(monkeypatch, "chế độ thai sản", _law_clears_the_gate,
                         ["Theo tài liệu bên ngoài, được nghỉ 06 tháng [2].", '{"supported": true}'])
    assert [c.chunk_id for c in response.citations] == ["blld-c174"]


def test_an_outside_handbook_named_in_the_question_keeps_the_question(monkeypatch):
    handbook = _labelled("bc-c10", "Sabbatical: every three years 37signals employees may take a 6-week paid sabbatical.",
                         "tham_khao_ngoai", "Basecamp handbook")

    def select(query, hits, **kwargs):
        return [{**h, "answer_window": h["content"]} for h in hits
                if (h["chunk_id"] == "bc-c10") == (kwargs.get("gate") is None)]

    response = _ask_with(monkeypatch, "Chính sách nghỉ sabbatical của 37signals như thế nào?", select,
                         ["Cứ ba năm được nghỉ 6 tuần có lương [1].", '{"supported": true}'],
                         retrieve=lambda query, **kwargs: ([handbook, RULE], [], []))
    assert [c.chunk_id for c in response.citations] == ["bc-c10"]
    assert not response.model_used.endswith("-rescue")


def test_kỷ_luật_is_not_a_law():
    from app.embedding_service import fold_text
    from app.rag_service import _NAMES_EXTERNAL

    assert not _NAMES_EXTERNAL.search(fold_text("quy định về kỷ luật lao động"))
    assert _NAMES_EXTERNAL.search(fold_text("Luật Doanh nghiệp quy định gì?"))
    assert _NAMES_EXTERNAL.search(fold_text("Bộ luật Lao động quy định kỷ luật thế nào?"))


def test_a_question_naming_the_law_is_answered_from_the_law(monkeypatch):
    response = _ask_with(monkeypatch, "Bộ luật Lao động quy định nghỉ thai sản bao lâu?", _law_clears_the_gate,
                         ["Được nghỉ 06 tháng [1].", '{"supported": true}'])
    assert [c.chunk_id for c in response.citations] == ["blld-c174"]


def test_an_out_of_scope_question_with_nothing_found_is_refused(monkeypatch):
    def select(query, hits, **kwargs):
        return []

    response = _ask_with(monkeypatch, "chế độ nghỉ phép trên mặt trăng", select, ["không phải JSON"])
    assert response.citations == []
