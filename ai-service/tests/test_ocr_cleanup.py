"""What is kept of a scan and of a PDF table (app/ocr_cleanup.py, app/document_parser.py)."""
import pymupdf

from app import document_parser
from app.font_converter import TCVN3_TO_UNICODE, normalize_vietnamese_text
from app.ocr_cleanup import clean_words, group_lines, lines_to_text


def word(text, x, line=1, conf=95, width=None, height=20):
    return {"text": text, "x": x, "y": line * 30, "width": width or 12 * len(text), "height": height,
            "confidence": conf, "line": (1, 1, line)}


def page_text(words):
    cleaned, _ = clean_words(words)
    return lines_to_text(group_lines(cleaned, [w["line"] for w in cleaned]))


def test_a_dot_leader_and_its_noise_are_cut_off_but_the_title_and_page_stay():
    words = [
        word("CHƯƠNG", 0, conf=93), word("I.", 100, conf=90), word("ĐỊNH", 140, conf=95),
        word("LỆ,.............................----2-------:", 220, conf=0, width=300),
        word("1711711111111111111111111111111111111", 560, conf=0), word("4", 900, conf=14),
    ]
    assert page_text(words) == "CHƯƠNG I. ĐỊNH LỆ, ...... 4"  # one clean leader: a contents page is told by it


def test_stamps_signatures_and_handwriting_are_left_out():
    words = [word("Chữ", 0), word("ký", 50), word("¬", 0, line=2, conf=48), word("NNG", 20, line=2, conf=0),
             word("`<..", 80, line=2, conf=0), word("(©\\MASAWV", 150, line=2, conf=0),
             word("EEEEEEEEEEESEEEEE", 0, line=3, conf=0), word("Chủ", 0, line=4), word("tịch", 50, line=4)]
    assert page_text(words) == "Chữ ký\nChủ tịch"


def test_numbers_and_confident_words_are_never_dropped():
    words = [word("Điều", 0), word("5.", 50), word("6.837", 100, conf=20), word("%", 200, conf=80)]
    assert page_text(words) == "Điều 5. 6.837 %"


def test_rows_with_wide_gaps_are_table_rows():
    rows = [("Tháng", "1", "2"), ("Doanh số", "5", "7"), ("Ngân sách", "30", "40")]
    words = [word(text, x, line=index + 1) for index, row in enumerate(rows) for text, x in zip(row, (0, 400, 700))]
    words += [word("Ghi", 0, line=5), word("chú", 40, line=5)]
    assert page_text(words) == "Tháng | 1 | 2\nDoanh số | 5 | 7\nNgân sách | 30 | 40\nGhi chú"


def test_one_wide_gap_alone_is_not_a_table():
    words = [word("Chủ", 0), word("tịch", 50), word("Tổng", 500), word("giám", 560)]
    assert page_text(words) == "Chủ tịch Tổng giám"


def test_a_legacy_font_title_on_a_unicode_page_is_converted_line_by_line():
    reverse = {unicode: legacy for legacy, unicode in TCVN3_TO_UNICODE.items()}
    clean = "Điều lệ công ty cổ phần Hội đồng quản trị"
    title = "".join(reverse.get(char, char) for char in clean)  # as a legacy font gives it
    body = "Hội đồng Quản trị có từ 03 đến 11 thành viên."
    out = normalize_vietnamese_text(f"{title}\n{body}").split("\n")
    assert out[1] == body  # a Unicode line is never touched
    assert out[0] == clean


def test_a_data_table_of_a_text_pdf_keeps_its_columns(tmp_path):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 60), "Bao cao doanh so", fontsize=12)
    cells = [["Thang", "1", "2"], ["Doanh so", "5", "7"], ["Ngan sach", "30", "40"]]
    for r, row in enumerate(cells):
        for c, value in enumerate(row):
            rect = pymupdf.Rect(72 + c * 120, 100 + r * 30, 192 + c * 120, 130 + r * 30)
            page.draw_rect(rect)
            page.insert_text((rect.x0 + 4, rect.y0 + 20), value, fontsize=11)
    page.insert_text((72, 260), "Ghi chu cuoi bang.", fontsize=11)
    path = tmp_path / "table.pdf"
    doc.save(path)
    doc.close()
    text = document_parser.extract_text_from_pdf(str(path))[0]["text"]
    assert "Thang: Doanh so; 1: 5; 2: 7" in text
    assert text.index("Bao cao") < text.index("Thang: Doanh so") < text.index("Ghi chu cuoi")


def test_a_contents_page_is_still_recognised_after_cleaning():
    from app.knowledge_graph.extract import pages_to_nodes
    toc = [word("MỤC", 0, conf=95), word("LỤC", 60, conf=95)]
    words = list(toc)
    for index, (title, number) in enumerate([("Điều 1. Định nghĩa", "4"), ("Điều 2. Tên công ty", "5"), ("Điều 3. Mục tiêu", "6")], start=2):
        words += [word(t, 40 * i, line=index) for i, t in enumerate(title.split())]
        words += [word("..............--2-------", 400, line=index, conf=0, width=200), word(number, 900, line=index, conf=20)]
    text = page_text(words)
    assert "...... 4" in text and "-2-" not in text
    nodes = pages_to_nodes([{"page": 1, "text": text}, {"page": 2, "text": "Điều 1. Định nghĩa\nNội dung của điều một."}])
    assert all("Định nghĩa ......" not in node["text"] for node in nodes if not node.get("is_garbage") and node.get("block_type") != "TOC")
