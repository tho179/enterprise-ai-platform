"""KB integration: .cypher loading and extraction certainty.

Inference (resolution, duplicates, versions, conflicts) is tested on Neo4j in
test_kb_inference.py.
"""
from app.knowledge_graph import schema
from app.knowledge_graph.cypher_loader import parse, split_statements
from app.knowledge_graph.extract import effective_date, extract_entities, heading_entity


# ------------------------------------------------------------- .cypher files
def test_cypher_blocks_are_parsed_by_name():
    text = "// header\n// :name A\nMATCH (n) RETURN n;\n\n// note\n// :name B\nRETURN 1;\n"
    assert parse(text) == {"A": "MATCH (n) RETURN n", "B": "RETURN 1"}


def test_schema_block_splits_into_statements():
    assert len(schema.CONSTRAINTS) == 15
    assert all(statement.startswith("CREATE") for statement in schema.CONSTRAINTS + schema.INDEXES)
    assert any("VECTOR INDEX" in statement for statement in schema.INDEXES)
    assert split_statements("A;\nB;\n") == ["A", "B"]


def test_retrieval_reads_only_current_non_duplicate_documents():
    for name in ("GRAPH_CANDIDATES", "EXPAND_REFERENCES", "EXPAND_SHARED_ENTITIES"):
        query = schema.QUERIES[name]
        assert "coalesce(d.is_current, true)" in query
        assert "d.duplicate_of IS NULL" in query


def test_quality_queries_are_loaded():
    assert {"Q_SIZE", "Q_COVERAGE", "Q_INTEGRITY", "Q_CONSISTENCY", "Q_FRESHNESS"} <= set(schema.QUALITY_QUERIES)


# ------------------------------------------------------- extraction certainty
def _by_name(text):
    return {entity["name"]: entity for entity in extract_entities(text)}


def test_mentions_carry_confidence_and_method():
    entities = _by_name("Hội đồng Quản trị họp theo Điều 15.")
    assert entities["Hội đồng Quản trị"]["method"] == "alias_full"
    assert entities["Điều 15"]["confidence"] == 0.95


def test_ocr_damaged_alias_matches_with_lower_confidence():
    # Real OCR output from "Phu luc sua doi dieu le lan 3 2".
    entity = _by_name("Vôn Điều Lệ của Công Tỳ là 5.431.327.770.000 đồng")["Vốn điều lệ"]
    assert entity["method"] == "alias_folded"
    assert entity["confidence"] < 0.7


def test_correct_spelling_keeps_the_higher_confidence():
    entity = _by_name("Vốn điều lệ của Công ty")["Vốn điều lệ"]
    assert entity["method"] == "alias_full"


def test_english_and_vietnamese_names_share_one_entity():
    english = _by_name("The Board of Directors approved the dividend.")
    vietnamese = _by_name("Hội đồng Quản trị thông qua cổ tức.")
    assert english["Hội đồng Quản trị"]["entity_id"] == vietnamese["Hội đồng Quản trị"]["entity_id"]
    assert english["Cổ tức"]["method"] == "alias_en"


def test_alias_needs_word_boundary():
    assert "Trái phiếu" not in _by_name("team bonding activities")  # "bond" inside a word
    assert "Trái phiếu" in _by_name("the company issued bonds")
    assert "Tổng Giám đốc" in _by_name("The CEO signed.")


def test_errors_found_by_the_precision_sample_are_fixed():
    # Each case comes from a mention labelled wrong in data/eval/kb_entity_sample.json.
    assert "Cổ phần" not in _by_name("CÔNG TY CỔ PHẦN HÀNG TIÊU DÙNG MASAN")
    assert "Cổ phần" in _by_name("Công ty Cổ phần Masan được chia thành 726.793.818 cổ phần")
    assert not any(e["type"] == "van_ban" for e in extract_entities("Điều 35: Nguyên Tắc Xử Lý Kỷ Luật Lao Động"))
    assert "Luật An toàn thông tin mạng" in _by_name("Luật An toàn thông tin Mạng 24/2018/QH14")
    assert "Nghị định 155/2020/NĐ-CP" in _by_name("Nghị định số 155/2020/NĐ- CP ngày 31")
    assert heading_entity(["Điều lệ lần thứ năm ký ngày 23 tháng 4 năm 2014"]) is None
    assert heading_entity(["CHƯƠNG XIV. TÀI KHOẢN NGÂN HÀNG VÀ HỆ THÓNG KÉ TOÁN34"]) is None


def test_numbers_are_normalised():
    assert "Điều 7" in _by_name("theo Điều 07 của Điều lệ")
    assert "5/3/2020" in _by_name("ký ngày 05/03/2020")


def test_heading_entity_is_low_confidence():
    entity = heading_entity(["Điều 3. Quyền và nghĩa vụ của cổ đông"])
    assert entity["method"] == "heading" and entity["confidence"] == 0.6


def test_effective_date_from_title_then_text():
    assert effective_date("Dieu le cong ty 2025", "") == ("2025-01-01", "title")
    assert effective_date("Phu luc", "Hà Nội, ngày 26 tháng 4 năm 2023") == ("2023-04-26", "text")
    assert effective_date("Phu luc", "không có ngày") == (None, None)


def test_amendment_date_is_the_latest_cited_date():
    # Opening of "Phu luc sua doi dieu le lan 3 1": it cites earlier versions first.
    head = ("Điều lệ ký ngày 23 tháng 4 năm 2012, lần thứ hai ký ngày 18 tháng 02 năm 2013. "
            "Nghị quyết số 09/2013 ngày 22/4/2013. Hôm nay, ngày 22 tháng 4 năm 2013")
    assert effective_date("Phu luc sua doi dieu le lan 3 1", head) == ("2013-04-22", "text")
