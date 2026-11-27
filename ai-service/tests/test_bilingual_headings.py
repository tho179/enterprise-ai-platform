from app.api.v1.extract import build_extract_chunks
from app.knowledge_graph.extract import _bilingual_heading_level, pages_to_nodes

POLICY = """ĐIỀU 4 QUY ĐỊNH VỀ QUẢN LÝ TRUY CẬP
2. Quyền truy cập / Access rights
Mỗi tài khoản quản trị gắn với một người. Each administrator is responsible for their own account.
3. Mật khẩu/ Passwords
Người dùng có trách nhiệm bảo vệ Mật khẩu của mình và không được chia sẻ cho người khác.
ĐIỀU 5 XỬ LÝ VI PHẠM
1. Người lao động/ người sử dụng lao động vi phạm sẽ bị xử lý theo nội quy."""


def test_bilingual_titles_are_sub_sections_and_clauses_are_not():
    assert _bilingual_heading_level("3. Mật khẩu/ Passwords") == 4
    assert _bilingual_heading_level("1.2. Phân loại thông tin / Classification levels") == 5
    # Vietnamese after the slash: an ordinary clause.
    assert _bilingual_heading_level("1. Người lao động/ người sử dụng lao động vi phạm") is None
    # A sentence, not a title.
    assert _bilingual_heading_level("2. Xem tài liệu / See the attached document for details.") is None


def test_the_password_rule_gets_its_own_section_under_its_article():
    nodes = pages_to_nodes([{"page": 1, "text": POLICY}])
    rule = next(node for node in nodes if "không được chia sẻ" in node["text"])
    assert rule["section_path"] == ["ĐIỀU 4 QUY ĐỊNH VỀ QUẢN LÝ TRUY CẬP", "3. Mật khẩu/ Passwords"]
    clause = next(node for node in nodes if node["text"].startswith("1. Người lao động"))
    assert clause["section_path"] == ["ĐIỀU 5 XỬ LÝ VI PHẠM"]

    chunks = build_extract_chunks([{"page": 1, "text": POLICY}])
    password = [chunk for chunk in chunks if chunk.sectionPath[-1:] == ["3. Mật khẩu/ Passwords"]]
    assert password and "Each administrator" not in password[0].content
