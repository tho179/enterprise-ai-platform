"""Titles in ordinary case ("2. Phạm vi áp dụng") in documents without Chương/Điều."""
from app.api.v1.extract import build_extract_chunks
from app.knowledge_graph.extract import pages_to_nodes

BODY = "Nhân viên đến cửa hàng trước giờ mở cửa và kiểm tra quầy kệ."


def _paths(*pages):
    nodes = pages_to_nodes([{"page": i, "text": "\n".join(lines)} for i, lines in enumerate(pages, start=1)])
    return [(node["text"], node["section_path"]) for node in nodes]


def _titles(*pages):
    return [path[-1] for text, path in _paths(*pages) if path and path[-1] == text]


def test_numbered_titles_in_ordinary_case_open_sections():
    paths = dict(_paths(["1. Mục đích", "Một.", "2. Phạm vi", "2.1 Đối tượng", "Hai.", "2.2. Thời gian", "Ba."]))
    assert paths["Một."] == ["1. Mục đích"]
    assert paths["Hai."] == ["2. Phạm vi", "2.1 Đối tượng"]
    assert paths["Ba."] == ["2. Phạm vi", "2.2. Thời gian"]


def test_each_section_is_its_own_chunk():
    text = "\n".join(["1. Mục đích", BODY, "2. Phạm vi áp dụng", BODY])
    chunks = build_extract_chunks([{"page": 1, "text": text}])
    assert [chunk.sectionPath for chunk in chunks] == [["1. Mục đích"], ["2. Phạm vi áp dụng"]]


def test_a_title_at_the_foot_of_a_page_keeps_its_body():
    paths = dict(_paths(["1. Mục đích", BODY, "2. Phạm vi"], ["Nội dung trang sau."]))
    assert paths["Nội dung trang sau."] == ["2. Phạm vi"]


def test_list_items_are_not_titles():
    assert _titles(["1. Hồ sơ gồm:", "1. Đơn xin việc", "2. Bản sao căn cước", "Nộp tại phòng Nhân sự."]) == []
    assert _titles([
        "1. Mục đích", BODY, "2. Hồ sơ", "Hồ sơ gồm có:", "1. Đơn xin việc", "2. Căn cước", "3. Bằng cấp",
        "Nộp tại phòng Nhân sự.", "3. Hiệu lực", "Từ ngày ký.",
    ]) == ["1. Mục đích", "2. Hồ sơ", "3. Hiệu lực"]


def test_sentences_are_not_titles():
    assert _titles(["1. Nhân viên phải mặc đồng phục.", BODY]) == []
    assert _titles(["1. Nhân viên phải đến cửa hàng trước giờ", "mở cửa để kiểm tra."]) == []
    assert _titles(["1. " + "Nhân viên " * 10 + "đi làm", BODY]) == []
    assert _titles(["2026. Năm kế hoạch", BODY]) == []


def test_numbers_start_again_under_each_roman_title():
    paths = dict(_paths([
        "I. Quy định chung", "1. Mục đích", "Một.", "II. Tổ chức thực hiện", "1. Trách nhiệm", "Hai.",
    ]))
    assert paths["Một."] == ["I. Quy định chung", "1. Mục đích"]
    assert paths["Hai."] == ["II. Tổ chức thực hiện", "1. Trách nhiệm"]


def test_upper_case_and_ordinary_titles_are_siblings():
    paths = dict(_paths(["1. MỤC ĐÍCH ÁP DỤNG", "Một.", "2. Phạm vi", "Hai.", "3. Mật khẩu / Passwords", "Ba."]))
    assert paths["Hai."] == ["2. Phạm vi"]
    assert paths["Ba."] == ["3. Mật khẩu / Passwords"]


def test_documents_with_articles_are_cut_as_before():
    paths = dict(_paths(["Điều 1. Phạm vi", "1. Đối tượng áp dụng", "", "Nội dung."]))
    assert paths["Nội dung."] == ["Điều 1. Phạm vi"]


def test_contents_lines_are_not_titles():
    paths = dict(_paths(
        ["1. Mục đích 3", "2. Phạm vi 4", "2.1 Đối tượng 4", "3. Hiệu lực 5"],
        ["1. Mục đích", "Một.", "2. Phạm vi", "Hai."],
    ))
    assert paths["Một."] == ["1. Mục đích"] and paths["Hai."] == ["2. Phạm vi"]


def test_a_title_lost_by_ocr_does_not_lend_its_sections_to_the_one_before():
    paths = dict(_paths(["3. Định nghĩa:", "Ba.", "S NOI DUNG", "", "5.1 Xử lý vụ việc", "Năm.", "5.2 XỬ LÝ TRỘM CẮP", "Sáu."]))
    assert paths["Ba. S NOI DUNG"] == ["3. Định nghĩa:"]
    assert paths["Năm."] == ["5.1 Xử lý vụ việc"]
    assert paths["Sáu."] == ["5.2 XỬ LÝ TRỘM CẮP"]


def test_a_colon_ends_a_title_whatever_follows():
    assert _titles(["2. Phạm vi áp dụng:", "mới hay mua bán, sát nhập."]) == ["2. Phạm vi áp dụng:"]
