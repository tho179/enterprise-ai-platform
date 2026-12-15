"""Questions that name a document are answered from that document."""
from app import document_scope
from app.config import settings
from app.document_scope import resolve

DOCUMENTS = [
    {"doc_id": "u2021", "title": "Điều lệ công ty - 2021", "source_type": "upload"},
    {"doc_id": "p2026", "title": "Dieu le cong ty 2026", "source_type": "pdf"},
    {"doc_id": "plk", "title": "Phu luc sua doi dieu le lan khac", "source_type": "pdf"},
    {"doc_id": "plk1", "title": "Phu luc sua doi dieu le lan khac 1", "source_type": "pdf"},
    {"doc_id": "noiquy", "title": "Noi quy lao dong", "source_type": "pdf"},
    {"doc_id": "gtc", "title": "Giới thiệu chung - Masan Consumer", "source_type": "web"},
    {"doc_id": "qt", "title": "Quản trị - Masan Consumer", "source_type": "web"},
]


def test_named_document_is_found_with_or_without_accents():
    scope = resolve("Theo Điều lệ công ty - 2021, Điều 27 quy định những gì?", DOCUMENTS)
    assert scope.document_ids == ["u2021"]
    assert resolve("theo noi quy lao dong, ket hon duoc nghi may ngay", DOCUMENTS).document_ids == ["noiquy"]


def test_year_tells_versions_apart():
    assert resolve("Theo Dieu le cong ty 2026, Điều 11 quy định gì?", DOCUMENTS).document_ids == ["p2026"]


def test_replaced_edition_leads_to_the_one_in_force():
    documents = [
        {"doc_id": "u2021", "title": "Điều lệ công ty - 2021", "current_id": "p2026",
         "current_title": "Dieu le cong ty 2026"},
        {"doc_id": "p2026", "title": "Dieu le cong ty 2026", "current_id": None, "current_title": None},
    ]
    scope = resolve("Theo Điều lệ công ty - 2021, Điều 27 quy định những gì?", documents)
    assert scope.document_ids == ["p2026"]
    assert scope.titles == ["Dieu le cong ty 2026"]
    assert scope.replaced == [("Điều lệ công ty - 2021", "Dieu le cong ty 2026")]
    assert scope.query == "Điều 27 quy định những gì?"
    assert resolve("Theo Điều lệ công ty 2026, Điều 27?", documents).replaced == []


def test_longest_title_wins():
    scope = resolve("Theo Phu luc sua doi dieu le lan khac 1, Điều 4 là gì?", DOCUMENTS)
    assert scope.document_ids == ["plk1"]
    assert resolve("Theo Phu luc sua doi dieu le lan khac, Điều 53?", DOCUMENTS).document_ids == ["plk"]


def test_title_and_lead_in_are_removed_from_the_search_query():
    scope = resolve('Theo trang "Giới thiệu chung - Masan Consumer", sự kiện nào diễn ra vào 4/1996?', DOCUMENTS)
    assert scope.document_ids == ["gtc"]
    assert scope.query == "sự kiện nào diễn ra vào 4/1996?"
    scope = resolve("Theo Nội quy lao động, người lao động kết hôn được nghỉ mấy ngày?", DOCUMENTS)
    assert scope.query == "người lao động kết hôn được nghỉ mấy ngày?"


def test_site_suffix_may_be_left_out_after_a_lead_in():
    assert resolve("Trang giới thiệu chung nói gì về năm 1996?", DOCUMENTS).document_ids == ["gtc"]
    assert resolve("Theo giới thiệu chung, Masan thành lập năm nào?", DOCUMENTS).document_ids == ["gtc"]


def test_page_title_without_suffix_is_a_topic_otherwise():
    documents = DOCUMENTS + [{"doc_id": "dhd", "title": "Đại hội đồng cổ đông - Masan Consumer", "source_type": "web"}]
    assert resolve("Quyền và nghĩa vụ của Đại hội đồng cổ đông gồm những gì?", documents) is None
    assert resolve("Theo trang Đại hội đồng cổ đông, lịch họp năm nay?", documents).document_ids == ["dhd"]
    assert resolve("Đại hội đồng cổ đông - Masan Consumer có tài liệu gì?", documents).document_ids == ["dhd"]


def test_short_titles_and_unnamed_questions_are_not_scoped():
    # "Quản trị" alone is an ordinary word, not the page "Quản trị - Masan Consumer".
    assert resolve("Ai chịu trách nhiệm quản trị rủi ro?", DOCUMENTS) is None
    assert resolve("Người lao động kết hôn được nghỉ mấy ngày?", DOCUMENTS) is None


def test_title_only_question_keeps_its_words():
    scope = resolve("Nội quy lao động", DOCUMENTS)
    assert scope.document_ids == ["noiquy"]
    assert scope.query == "Nội quy lao động"


def test_switch_off(monkeypatch):
    monkeypatch.setattr(settings, "DOCUMENT_SCOPE", False)
    assert resolve("Theo Nội quy lao động, nghỉ mấy ngày?", DOCUMENTS) is None


def test_titles_unavailable_means_no_scope(monkeypatch):
    def boom():
        raise RuntimeError("neo4j down")

    document_scope.invalidate()
    monkeypatch.setattr(document_scope, "_load_titles", boom)
    assert resolve("Theo Nội quy lao động, nghỉ mấy ngày?") is None


def test_an_edition_is_also_known_by_its_short_name():
    documents = [
        {"doc_id": "u2021", "title": "Điều lệ công ty - 2021", "current_id": "p2026",
         "current_title": "Dieu le cong ty 2026"},
        {"doc_id": "p2026", "title": "Dieu le cong ty 2026"},
    ]
    for question in (
        "Theo Điều lệ 2021, Hội đồng Quản trị có bao nhiêu thành viên?",
        "Theo điều lệ năm 2021, Hội đồng Quản trị có bao nhiêu thành viên?",
        "Theo điều lệ công ty năm 2021, Hội đồng Quản trị có bao nhiêu thành viên?",
    ):
        scope = resolve(question, documents)
        assert scope.document_ids == ["p2026"], question
        assert scope.replaced == [("Điều lệ công ty - 2021", "Dieu le cong ty 2026")]
        assert scope.query == "Hội đồng Quản trị có bao nhiêu thành viên?"
    assert resolve("Năm 2021 công ty có sửa điều lệ không?", documents) is None
    assert resolve("Điều lệ 2026 nói gì về cổ tức?", documents).replaced == []
