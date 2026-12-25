"""Comparing an uploaded file with the knowledge base (knowledge_graph/compare.py).

Thresholds are those of rule DUP_trung_lap; the situations are the ones found in
the real corpus (editions of the charter, amendments, OCR copies).
"""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.knowledge_graph import compare as cmp
from app.main import app

THRESHOLDS = {"duplicate": 0.95, "similar": 0.8, "min_ratio": 0.6}


def articles(count, capital="6.837 tỷ đồng", first=1):
    chunks = []
    for number in range(first, first + count):
        body = f"Quy định thứ {number} của công ty về nội dung quản trị nhóm {number * 7} áp dụng tại mọi đơn vị {number * 13}."
        if number == 5:
            body = f"Vốn điều lệ của Công ty là {capital}. " + body
        chunks.append({"text": f"Điều {number}. Nội dung {number}\n{body}", "section_path": [f"Điều {number}. Nội dung {number}"]})
    return chunks


def doc(doc_id, title, chunks, **extra):
    return cmp.Document(doc_id=doc_id, title=title, chunks=chunks, **extra)


def verdict(new, others, **extra):
    return cmp.compare(new, others, **THRESHOLDS, **extra)


def test_the_same_text_is_a_copy_of_the_document_that_is_kept():
    kept = doc("up", "Điều lệ công ty - 2021", articles(40))
    offline = doc("pdf", "Dieu le cong ty 2021", articles(40), source_type="pdf", duplicate_of="up")
    result = verdict(doc("new", "Bản quét", articles(40)), [offline, kept])
    assert (result["verdict"], result["targetId"]) == ("DUPLICATE", "up")
    assert [c["documentId"] for c in result["candidates"]] == ["up"]  # a copy is not a second candidate
    assert result["changes"] is None and result["comparedWith"] == 1


def test_a_later_year_is_a_new_edition_even_when_only_one_number_changes():
    old = doc("d25", "Điều lệ công ty 2025", articles(60))
    result = verdict(doc("new", "Điều lệ công ty 2026", articles(60, capital="7.000 tỷ đồng")), [old])
    assert (result["verdict"], result["targetId"]) == ("NEW_VERSION", "d25")
    [changed] = result["changes"]["changed"]
    assert changed["section"] == "Điều 5. Nội dung 5"
    assert "6.837" in changed["before"][0] and "7.000" in changed["after"][0]
    assert result["changes"]["unchangedCount"] == 59


def test_a_near_copy_with_another_number_is_left_to_a_person():
    old = doc("d", "Quy chế chi tiêu", articles(60))
    result = verdict(doc("new", "Quy chế chi tiêu", articles(60, capital="7.000 tỷ đồng")), [old])
    assert (result["verdict"], result["targetId"]) == ("UNSURE", "d")
    assert "1 câu đổi số liệu" in result["reasons"][0] and "7.000" in result["reasons"][1]


def test_the_same_page_scanned_twice_stays_a_copy_but_shows_what_differs():
    old = doc("d", "Quy chế chi tiêu", articles(60))
    scan = articles(60)
    scan[9]["text"] = scan[9]["text"].replace("áp dụng tại mọi đơn vị", "ap dụnq tai moi dom vj")
    result = verdict(doc("new", "Quy chế chi tiêu", scan), [old])
    assert result["verdict"] == "DUPLICATE"
    assert result["changes"]["changedCount"] == 1 and "1 mục khác nhau" in " ".join(result["reasons"])


def test_a_longer_text_that_contains_the_old_one_is_not_a_copy():
    old = doc("old", "Quy chế chi tiêu", articles(40))
    assert verdict(doc("new", "Quy chế chi tiêu", articles(50)), [old])["verdict"] == "NEW_VERSION"
    other_name = verdict(doc("new", "Sổ tay tài chính", articles(50)), [old])
    assert other_name["verdict"] == "UNSURE" and "nằm trong văn bản này" in other_name["reasons"][0]


def test_the_new_edition_replaces_the_one_in_force_not_an_older_one():
    d21 = doc("d21", "Điều lệ công ty 2021", articles(40), is_current=False, superseded_by="d25")
    d25 = doc("d25", "Điều lệ công ty 2025", articles(46))
    result = verdict(doc("new", "Điều lệ công ty 2026", articles(52)), [d21, d25])
    assert (result["verdict"], result["targetId"]) == ("NEW_VERSION", "d25")


def test_an_older_edition_never_replaces_a_newer_one():
    d26 = doc("d26", "Điều lệ công ty 2026", articles(46))
    late = articles(40) + [{"text": "Điều lệ này thay thế Điều lệ công ty trước đây.", "section_path": []}]
    result = verdict(doc("new", "Điều lệ công ty 2020", late), [d26])
    assert (result["verdict"], result["targetId"]) == ("OLD_VERSION", "d26")


def test_a_text_that_says_what_it_replaces_is_an_edition_under_any_name():
    old = doc("old", "Quy chế chi tiêu nội bộ", articles(40))
    text = [{"text": "Quy định này thay thế Quy chế chi tiêu nội bộ ban hành trước đây.", "section_path": []}]
    result = verdict(doc("new", "Quy định về mua sắm và thanh toán", text + articles(40, first=200)), [old])
    assert (result["verdict"], result["targetId"]) == ("NEW_VERSION", "old")


@pytest.mark.parametrize("sentence", [
    # The list of company leaders was taken for a new edition of the charter.
    "Tài liệu chỉ dùng để tra cứu, không thay thế quyết định bổ nhiệm. 1. Hội đồng Quản trị. Chủ tịch ký Điều lệ Công ty ngày 26/06/2026.",
    "Bản tóm tắt này không thay thế Điều lệ công ty.",
    "Bản tóm tắt này không có giá trị thay thế Điều lệ công ty.",
    "Luật Doanh nghiệp và các văn bản sửa đổi, bổ sung hoặc thay thế (nếu có). Điều lệ công ty là văn bản cao nhất.",
    "Quy định cũ đã được thay thế bởi Điều lệ công ty.",
    "Hội đồng bầu người thay thế theo Điều lệ công ty.",
])
def test_a_text_that_only_mentions_another_one_does_not_replace_it(sentence):
    charter = doc("d", "Điều lệ công ty 2026", articles(40))
    text = [{"text": sentence, "section_path": []}] + articles(6, first=300)
    assert verdict(doc("new", "Danh sách Ban lãnh đạo", text), [charter])["verdict"] == "NEW"


@pytest.mark.parametrize("sentence", [
    "Quy định này thay thế cho Điều lệ công ty ngày 01/04/2021.",
    "Quy định này thay thế các văn bản sau: 1. Nội quy cũ; 2. Điều lệ công ty.",
    "Quy định này thay thế bản ban hành kèm theo Quyết định số 5 về Điều lệ công ty.",
    "Quy định cũ không còn hiệu lực và thay thế Điều lệ công ty.",
    "Văn bản này không thay thế Luật Doanh nghiệp. Văn bản này thay thế Điều lệ công ty.",
])
def test_a_replaced_name_is_found_in_the_usual_wordings(sentence):
    charter = doc("d", "Điều lệ công ty 2021", articles(40))
    text = [{"text": sentence, "section_path": []}] + articles(6, first=300)
    assert verdict(doc("new", "Quy định chung", text), [charter])["verdict"] == "NEW_VERSION"


def test_an_amendment_names_its_base_and_its_articles():
    base = doc("d", "Điều lệ công ty 2025", articles(60))
    text = [{"text": "PHỤ LỤC SỬA ĐỔI. Căn cứ Điều lệ Công ty; nay sửa đổi như sau: "
                     "1. Sửa đổi khoản 2 Điều 15 như sau: “2. Nhiệm kỳ là năm năm kể từ ngày được bầu.” "
                     "2. Bãi bỏ Điều 20.", "section_path": []}]
    result = verdict(doc("new", "Phụ lục lần 4", text), [base])
    assert (result["verdict"], result["targetId"]) == ("AMENDS", "d")
    assert [(a["article"], a["clauses"], a["action"]) for a in result["amendedArticles"]] == [
        ("15", ["2"], "sua_doi"), ("20", [], "bai_bo")]


def test_an_amendment_shows_only_the_clauses_it_changes():
    # The articles it does not restate are untouched, never "removed".
    base = doc("d", "Điều lệ công ty 2025", [
        {"text": "Điều 15. Hội đồng Quản trị\n1. Hội đồng có từ 03 đến 11 thành viên. Nhiệm kỳ không quá năm năm. "
                 "2. Cổ đông nắm giữ từ 10% tổng số cổ phần được đề cử một ứng viên.",
         "section_path": ["Điều 15. Hội đồng Quản trị"]}] + articles(40, first=100))
    text = [{"text": "BẢN ĐIỀU CHỈNH. Căn cứ Điều lệ Công ty 2025, nay sửa đổi như sau: "
                     "1. Sửa đổi khoản 1 Điều 15 như sau: “1. Hội đồng có từ 05 đến 20 thành viên. Nhiệm kỳ không quá năm năm.” "
                     "2. Bãi bỏ Điều 120. Điều 2. Hiệu lực thi hành. Có hiệu lực từ ngày ký.", "section_path": []}]
    result = verdict(doc("new", "Bản điều chỉnh lần 1", text), [base])
    changes = result["changes"]
    assert (result["verdict"], changes["targetId"], changes["amendment"]) == ("AMENDS", "d", True)
    assert (changes["changedCount"], changes["addedCount"], changes["removedCount"]) == (1, 0, 1)
    assert changes["unchangedCount"] == 39  # every article it does not name
    changed = changes["changed"][0]
    assert changed["section"].endswith("khoản 1") and "Hiệu lực" not in " ".join(changed["after"])
    assert any("03 đến 11" in line for line in changed["before"])
    assert any("05 đến 20" in line for line in changed["after"])
    assert "Nhiệm kỳ không quá năm năm" not in " ".join(changed["before"] + changed["after"])  # clause 2 and the same words stay out


def test_two_alike_texts_without_a_sign_are_left_to_a_person():
    # Two different amendments of the charter share 85 % of their text.
    other = doc("a", "Phụ lục hợp đồng số 1", articles(40))
    result = verdict(doc("new", "Biên bản thỏa thuận chung", articles(36) + articles(6, first=300)), [other])
    assert (result["verdict"], result["targetId"]) == ("UNSURE", "a")
    assert result["changes"]["targetId"] == "a"


def test_a_document_of_its_own_and_a_short_text():
    other = doc("a", "Nội quy lao động", articles(40))
    assert verdict(doc("new", "Quy trình mua hàng", articles(40, first=500)), [other])["verdict"] == "NEW"
    assert verdict(doc("new", "Thông báo", [{"text": "Kính gửi các đơn vị.", "section_path": []}]), [other])["verdict"] == "NEW"
    assert verdict(doc("new", "Thông báo", articles(3)), [])["comparedWith"] == 0


def test_the_next_version_of_a_document_is_compared_with_itself():
    own = doc("self", "Nội quy lao động", articles(40))
    result = verdict(doc("self", "Nội quy lao động", articles(42)), [own], previous_id="self")
    assert result["verdict"] == "NEW" and result["candidates"] == []
    assert (result["changes"]["targetId"], result["changes"]["addedCount"]) == ("self", 2)


def test_the_same_file_waiting_for_review_is_a_copy_but_never_replaced():
    pending = doc("p", "Nội quy 2025", articles(40), source_type="pending")
    same = verdict(doc("new", "Nội quy 2025", articles(40)), [pending])
    assert same["verdict"] == "DUPLICATE" and "đang chờ duyệt" in " ".join(same["reasons"])
    assert verdict(doc("new", "Nội quy 2026", articles(50)), [pending])["verdict"] == "NEW"


def test_an_inserted_article_does_not_make_the_following_ones_look_changed():
    old = doc("old", "Nội quy", articles(10))
    moved = [{"text": "Điều 1. Giải thích từ ngữ\nNgười lao động là người làm việc theo hợp đồng có thời hạn.",
              "section_path": ["Điều 1. Giải thích từ ngữ"]}]
    for chunk in articles(10):
        number = int(chunk["section_path"][0].split(".")[0].split()[1])
        heading = f"Điều {number + 1}. Nội dung {number}"
        moved.append({"text": chunk["text"].split("\n")[1], "section_path": [heading]})
    diff = cmp.changes(doc("new", "Nội quy", moved), old)
    assert [item["section"] for item in diff["added"]] == ["Điều 1. Giải thích từ ngữ"]
    assert diff["removedCount"] == 0


def test_an_article_split_in_two_by_a_scan_and_moved_text_are_not_changes():
    long = [{"text": "Điều 1. Thành phần\nHội đồng Quản trị có từ 03 đến 11 thành viên.", "section_path": ["Điều 1. Thành phần"]},
            {"text": "Nhiệm kỳ của thành viên Hội đồng Quản trị là năm năm.", "section_path": ["Điều 1. Thành phần"]},
            {"text": "Điều 2. Cuộc họp\nCuộc họp diễn ra mỗi quý một lần.", "section_path": ["Điều 2. Cuộc họp"]}]
    scan = [dict(long[0]), {**long[1], "section_path": ["Điều 1. Thành phẩn và Ứng cứ"]},
            {"text": long[2]["text"], "section_path": ["Điều 2. Cuộc họp"]}]
    assert cmp.changes(doc("new", "Quy chế", scan), doc("old", "Quy chế", long))["changed"] == []

    moved = [{**long[0], "text": "Điều 1. Thành phần"}, long[1], {**long[2], "text": long[2]["text"] + "\n" + long[0]["text"].split("\n")[1]}]
    diff = cmp.changes(doc("new", "Quy chế", moved), doc("old", "Quy chế", long))
    assert (diff["changedCount"], diff["removedCount"], diff["addedCount"]) == (0, 0, 0)


def test_people_who_lose_access_are_pointed_out():
    old = doc("old", "Nội quy 2025", articles(40))
    result = verdict(doc("new", "Nội quy 2026", articles(44), allowed_roles=["HR"]), [old])
    assert result["verdict"] == "NEW_VERSION" and result["warnings"]


def test_endpoint_passes_pending_versions_and_hides_failures(monkeypatch):
    from app.api.v1 import compare as api

    seen = {}

    def fake(new, pending, previous_id=None, target_id=None):
        seen.update(new=new, pending=pending, previous=previous_id, target=target_id)
        if new.title == "hỏng":
            raise RuntimeError("bolt://neo4j")
        return {"verdict": "NEW"}

    monkeypatch.setattr(api, "_graph_enabled", lambda: True)
    monkeypatch.setattr(api, "compare_document", fake)
    client = TestClient(app, headers={"X-Internal-Token": settings.INTERNAL_API_TOKEN or ""})
    body = {"documentId": "d1", "title": "Nội quy", "chunks": [{"content": "a", "sectionPath": ["Điều 1"]}],
            "pending": [{"documentId": "d2", "title": "Khác", "chunks": [{"content": "b"}]}], "nextVersion": True}
    assert client.post("/api/v1/compare", json=body).json() == {"verdict": "NEW"}
    assert seen["previous"] == "d1" and seen["pending"][0].source_type == "pending"
    assert seen["new"].chunks == [{"text": "a", "section_path": ["Điều 1"]}]
    failed = client.post("/api/v1/compare", json={**body, "title": "hỏng"})
    assert failed.status_code == 503 and "bolt" not in failed.text
    assert client.post("/api/v1/compare", json={**body, "chunks": []}).status_code == 400
