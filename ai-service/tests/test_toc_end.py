from app.knowledge_graph import pipeline
from app.knowledge_graph.extract import pages_to_nodes

TOC = """Table of Contents
1. Introduction ........................................ 1
2. Authenticator Assurance Levels ...................... 4
3. Authenticator and Verifier Requirements ............. 9"""

BODY = """1. Introduction
This section is informative. Memorized secrets are called passwords.
2. Authenticator Assurance Levels
Verifiers shall not impose composition rules for passwords."""


def test_content_after_a_contents_page_is_kept_without_vietnamese_headings():
    nodes = pages_to_nodes([
        {"page": 1, "text": "NIST Special Publication 800-63B"},
        {"page": 2, "text": TOC},
        {"page": 3, "text": BODY},
    ])
    kept = [node for node in nodes if not node.get("is_garbage")]
    assert any("composition rules" in node["text"] for node in kept)
    assert all("....." not in node["text"] for node in kept)


def test_a_contents_page_spanning_two_pages_is_still_dropped():
    nodes = pages_to_nodes([
        {"page": 1, "text": TOC},
        {"page": 2, "text": "4. Session Management ............................ 40"},
        {"page": 3, "text": BODY},
    ])
    dropped = [node for node in nodes if node.get("is_garbage")]
    assert any("Session Management" in node["text"] for node in dropped)
    assert any("composition rules" in node["text"] for node in nodes if not node.get("is_garbage"))


def kept(*texts):
    nodes = pages_to_nodes([{"page": number, "text": text} for number, text in enumerate(texts, start=1)])
    return " ".join(node["text"] for node in nodes if not node["is_garbage"])


def test_dots_inside_a_sentence_do_not_hide_the_rest_of_the_page():
    # The password rules of the security policy were lost to its list of characters.
    text = kept(
        "Điều 4. Mật khẩu\nMật khẩu gồm chữ hoa, chữ thường, số và ký tự đặc biệt (!@#$%^&*()....).\n"
        "Mật khẩu phải được thay đổi sau 180 ngày.\nĐiều 5. Kỷ luật\nVi phạm bị khiển trách."
    )
    assert "ký tự đặc biệt" in text and "180 ngày" in text and "khiển trách" in text


def test_a_form_with_blanks_to_fill_in_is_kept():
    text = kept(
        "Kính gửi: ..........................\n1. Họ tên: .................... Giới tính: ............\n"
        "2. Ngày sinh: ..../..../.......\n3. Số giấy phép lao động: ................\n"
        "Hồ sơ gửi kèm gồm bản sao hộ chiếu."
    )
    assert "Số giấy phép lao động" in text and "bản sao hộ chiếu" in text


def test_a_scanned_contents_page_without_a_title_is_dropped():
    # OCR reads the page numbers badly, so the entries are told by their words.
    text = kept(
        "Chương I NHỮNG QUY ĐỊNH CHUNG ............ 5-5 S% 2123\nChương II TIỀN LƯƠNG ........ -s« 6\n"
        "Chương III BẢO HIỂM .............. cee",
        "Chương IV KỶ LUẬT ............. 24",
        "Chương I NHỮNG QUY ĐỊNH CHUNG\nĐiều 1. Phạm vi\nÁp dụng cho mọi người lao động.",
    )
    assert "TIỀN LƯƠNG" not in text and "KỶ LUẬT" not in text and "mọi người lao động" in text


def test_the_body_may_start_on_the_contents_page():
    text = kept(
        "MỤC LỤC\nChương I QUY ĐỊNH CHUNG 1\nĐiều 1. Phạm vi ........... 1\nĐiều 2. Đối tượng ......... 2\n"
        "Chương I QUY ĐỊNH CHUNG\nĐiều 1. Phạm vi\nÁp dụng cho Công ty."
    )
    assert "Đối tượng" not in text and text.count("QUY ĐỊNH CHUNG") == 1 and "Áp dụng cho Công ty" in text


class FakeStore:
    def __init__(self):
        self.deleted, self.saved = [], None

    def find_current(self, _source_uri):
        return {"doc_id": "old", "content_hash": "h", "version": 2, "title": "t", "authority": "noi_bo_bat_buoc",
                "domain": None, "sensitivity": "mat", "allowed_roles": ["HR"]}

    def delete_document(self, doc_id):
        self.deleted.append(doc_id)

    def upsert_record(self, _kb_id, _name, record):
        self.saved = record


def test_reading_a_file_again_replaces_its_passages_and_keeps_its_labels(monkeypatch):
    record = {"doc": {"doc_id": "new", "source_uri": "data/x.pdf", "version": 1}, "chunks": [{}, {}]}
    monkeypatch.setattr(pipeline, "build_pdf_record", lambda path: record)
    store = FakeStore()
    result = pipeline.reread_pdf(store, "data/x.pdf")
    assert store.deleted == ["old"] and (result["action"], result["chunks"]) == ("reread", 2)
    doc = store.saved["doc"]
    assert (doc["version"], doc["sensitivity"], doc["allowed_roles"]) == (2, "mat", ["HR"])
    assert "domain" not in doc
