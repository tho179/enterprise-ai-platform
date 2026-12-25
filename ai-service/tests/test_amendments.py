"""Reading partial amendments (app/knowledge_graph/amendments.py).

The texts are taken from the charter amendments of KB1, OCR errors included.
"""
import threading

from app.knowledge_graph import amendments as am
from app.rag_service import _with_amendment_notes
from app.schemas import CitationItem


def test_dotted_clauses_belong_to_the_article():
    text = "1.2. Sửa đối, bố sung Điều 13.3 và 13.4 Điều lệ như sau: “Điều 13. Đại Hội Đồng Cổ Đông"
    assert am.extract_directives(text) == [
        {"action": "sua_doi", "article": "13", "clauses": ["3", "4"]}
    ]


def test_ocr_damaged_action_and_quoted_new_text():
    text = "1. Sửa đôi, bô sung Điều 3.1 Điều lệ: “Điều 3. Mục tiêu hoạt động của Công ty"
    assert am.extract_directives(text) == [
        {"action": "sua_doi", "article": "3", "clauses": ["1"]}
    ]


def test_clause_before_article_whole_article_and_repeal():
    text = (
        "1. Sửa đổi khoản 2 Điều 15 như sau: “2. Nhiệm kỳ …” "
        "2. Sửa đổi Điều 5 như sau: “Điều 5. Vốn điều lệ …” "
        "3. Bãi bỏ Điều 20. 4. Bổ sung Điều 42a như sau: “Điều 42a. …”"
    )
    assert am.extract_directives(text) == [
        {"action": "sua_doi", "article": "15", "clauses": ["2"]},
        {"action": "sua_doi", "article": "5", "clauses": []},
        {"action": "bai_bo", "article": "20", "clauses": []},
        {"action": "bo_sung", "article": "42a", "clauses": []},
    ]


def test_a_mention_of_an_earlier_change_is_not_a_directive():
    # A law citing the article that amended it does not announce new text.
    text = "Khoản này được sửa đổi, bổ sung tại Điều 2 của Luật số 20/2023/QH15 và có hiệu lực từ ngày 1/7/2024."
    assert am.extract_directives(text) == []


def test_article_of_reads_the_last_article_of_the_section_path():
    assert am.article_of(["CHƯƠNG IV VỐN ĐIỀU LỆ", "Điều 13. Đại hội đồng cổ đông"]) == "13"
    assert am.article_of(["CHƯƠNG I", "Diều 5. Vốn điều lệ"]) == "5"  # OCR "Diều"
    assert am.article_of(["CHƯƠNG I ĐỊNH NGHĨA"]) is None
    assert am.article_of(None) is None


def test_series_key_drops_the_year_and_punctuation():
    assert am.series_key("Điều lệ công ty - 2021") == am.series_key("Dieu le cong ty 2026") == "dieu le cong ty"


def _doc(doc_id, title, *texts):
    return {
        "doc_id": doc_id,
        "title": title,
        "chunks": [{"chunk_id": f"{doc_id}-{i}", "text": text} for i, text in enumerate(texts)],
    }


CHARTER_2021 = _doc("d21", "Điều lệ công ty - 2021", "Điều 5. Vốn điều lệ …")
CHARTER_2026 = _doc("d26", "Dieu le cong ty 2026", "Điều 5. Vốn điều lệ …")
AMENDMENT = _doc(
    "p5",
    "Phu luc sua doi dieu le lan 5 1",
    "BẢN ĐIỀU CHỈNH ĐIỀU LỆ CÔNG TY CỔ PHẦN (Lần thứ năm) Căn cứ Điều lệ Công ty ký ngày 01/4/2021 …",
    "1. Sửa đổi, bổ sung Điều 5.1 Điều lệ như sau: “Điều 5. Vốn điều lệ …”",
)


def test_measure_links_an_amendment_to_every_edition_it_names():
    measured = am.measure([CHARTER_2021, CHARTER_2026, AMENDMENT])
    assert measured["directives"] == [
        {"doc_id": "p5", "chunk_id": "p5-1", "action": "sua_doi", "article": "5", "clauses": ["1"]}
    ]
    assert measured["mentions"] == [{"amendment": "p5", "key": "dieu le cong ty", "bases": ["d21", "d26"]}]


def test_measure_ignores_an_amendment_of_a_document_outside_the_kb():
    decree = _doc(
        "nd85", "Nghị định 85/2021/NĐ-CP sửa đổi Nghị định 52/2013/NĐ-CP",
        "Nghị định sửa đổi, bổ sung một số điều của Nghị định số 52/2013/NĐ-CP. "
        "1. Sửa đổi khoản 2 Điều 3 như sau: “2. …”",
    )
    assert am.measure([CHARTER_2021, decree]) == {"directives": [], "mentions": []}


def test_measure_ignores_directive_like_text_outside_an_amendment():
    charter = _doc("d", "Dieu le cong ty 2026", "Điều 60. Việc sửa đổi Điều 5 như sau phải được ĐHĐCĐ thông qua")
    assert am.measure([charter, CHARTER_2021]) == {"directives": [], "mentions": []}


def test_chunk_articles():
    doc = {"doc_id": "d", "chunks": [
        {"chunk_id": "a", "section_path": ["CHƯƠNG II", "Điều 13. Đại hội"]},
        {"chunk_id": "b", "section_path": ["CHƯƠNG II"]},
    ]}
    assert am.chunk_articles([doc]) == [{"chunk_id": "a", "article": "13"}]


def _citation(index, note=None):
    return CitationItem(index=index, chunk_id=f"c{index}", score=1.0, pages="Trang 1",
                        snippet="…", amended_note=note)


def test_answer_warns_once_per_amended_article():
    note = 'Điều 13 (khoản 3, 4) đã được sửa đổi bởi "Bản điều chỉnh lần 1", hiệu lực 28/04/2026'
    answer = _with_amendment_notes("Trả lời [1][2].", [_citation(1, note), _citation(2, note), _citation(3)])
    assert answer == f"Trả lời [1][2].\n\n> **Lưu ý:** {note}."
    assert _with_amendment_notes("Trả lời.", [_citation(1)]) == "Trả lời."


def test_the_next_directive_does_not_lend_its_announcement():
    text = "1. Bổ sung Điều 5 của Luật Doanh nghiệp vào căn cứ. 2. Sửa đổi Điều 6 như sau: “Điều 6. …”"
    assert am.extract_directives(text) == [{"action": "sua_doi", "article": "6", "clauses": []}]


def test_qdrant_flags_hide_replaced_chunks_and_clear_old_flags():
    from qdrant_client import QdrantClient
    from qdrant_client.models import (Distance, FieldCondition, Filter, MatchValue, PointStruct,
                                      VectorParams)

    from app.qdrant_service import QdrantService

    service = QdrantService.__new__(QdrantService)
    service.client, service.collection_name = QdrantClient(":memory:"), "t"
    service.client.create_collection("t", vectors_config=VectorParams(size=2, distance=Distance.COSINE))
    service.client.upsert("t", [PointStruct(id=i, vector=[1.0, 0.0], payload={"chunk_id": f"c{i}"})
                                for i in range(3)])
    # The retriever's filter (app/retriever.py): replaced chunks are skipped.
    visible = Filter(must_not=[FieldCondition(key="superseded", match=MatchValue(value=True))])

    def shown():
        points, _ = service.client.scroll("t", scroll_filter=visible, with_payload=True)
        return {p.payload["chunk_id"]: p.payload.get("amended_note") for p in points}

    service.set_amendment_flags([
        {"chunk_id": "c0", "superseded": True, "amended_note": "Điều 5 đã được sửa đổi"},
        {"chunk_id": "c1", "superseded": False, "amended_note": "Điều 13 (khoản 3) đã được sửa đổi"},
    ])
    assert shown() == {"c1": "Điều 13 (khoản 3) đã được sửa đổi", "c2": None}

    service.set_amendment_flags([])  # the amendment was deleted
    assert shown() == {"c0": None, "c1": None, "c2": None}


def test_a_reviewer_names_the_base_or_rules_the_amendment_out():
    silent = _doc("p9", "Phu luc lan 9", "1. Sửa đổi, bổ sung Điều 5.1 như sau: “Điều 5. Vốn điều lệ …”")
    assert am.measure([CHARTER_2021, CHARTER_2026, silent])["mentions"] == []
    declared = am.measure([CHARTER_2021, CHARTER_2026, {**silent, "amends": "d26"}])
    assert declared["mentions"] == [{"amendment": "p9", "key": "dieu le cong ty", "bases": ["d21", "d26"]}]
    assert am.measure([CHARTER_2021, CHARTER_2026, {**AMENDMENT, "standalone": True}])["mentions"] == []


def test_answers_are_not_cacheable_until_the_rules_have_run(monkeypatch):
    from app.knowledge_graph import service

    running, finish = threading.Event(), threading.Event()

    def rules(qdrant=None):
        running.set()
        finish.wait(5)

    monkeypatch.setattr(service, "_graph_enabled", lambda: True)
    monkeypatch.setattr(service, "sync_amendments", rules)
    monkeypatch.setattr(service, "_amendment_timer", None)
    assert not service.amendments_pending()
    service.schedule_amendments(delay=0.01)
    assert running.wait(5) and service.amendments_pending()
    finish.set()
    service._amendment_timer.join(5)
    assert not service.amendments_pending()


def test_note_is_left_out_when_the_answer_names_the_amendment():
    note = 'Điều 4 (khoản 3) đã được sửa đổi bởi "Bản điều chỉnh chính sách an ninh thông tin", hiệu lực 20/12/2026'
    named = 'Theo "Bản điều chỉnh chính sách an ninh thông tin", khóa 60 phút [1].'
    assert _with_amendment_notes(named, [_citation(1, note)]) == named
    assert _with_amendment_notes("Khóa 30 phút [1].", [_citation(1, note)]).endswith(f"> **Lưu ý:** {note}.")


def test_split_answers_share_one_note_at_the_end():
    from app.agent import questions
    from app.schemas import AskResponse

    note = "> **Lưu ý:** Điều 4 (khoản 3) đã được sửa đổi."

    def one(text):
        return AskResponse(success=True, query="q", answer=f"{text} [1]\n\n{note}", citations=[_citation(1)],
                           execution_time_ms=0.0, model_used="m")

    joined = questions.join("q", ["Hỏi một?", "Hỏi hai?"], [one("Ba lần"), one("Sáu mươi phút")])
    assert joined.answer.count(note) == 1
    assert joined.answer.rstrip().endswith(note)
    assert joined.answer.index("Hỏi hai") < joined.answer.index(note)
