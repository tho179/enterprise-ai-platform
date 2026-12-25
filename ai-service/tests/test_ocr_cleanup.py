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


def test_page_headers_and_footers_are_removed_but_the_body_stays():
    from app.document_parser import strip_running_lines
    pages = [{"page": n, "text": "Nội bộ / Use Only\n" + "\n".join(
        f"Quy định số {k} áp dụng cho toàn bộ nhân viên của công ty ở trang {n}, không có ngoại lệ nào" for k in range(6))
        + f"\nTrang {n}/21"} for n in range(1, 9)]
    cleaned = strip_running_lines(pages)
    assert len(cleaned[2]["text"].splitlines()) == 6 and cleaned[2]["text"].startswith("Quy định số 0")
    assert all("Use Only" not in page["text"] and "Trang" not in page["text"] for page in cleaned)


def test_a_short_document_or_a_one_off_line_is_left_alone():
    from app.document_parser import strip_running_lines
    short = [{"page": n, "text": f"Nội bộ\nNội dung {n}"} for n in range(1, 4)]
    assert strip_running_lines(short) == short
    pages = [{"page": n, "text": f"Nội dung trang {n}\nCuối trang {n * 7}"} for n in range(1, 9)]
    pages[0]["text"] = "Kính gửi các đơn vị\n" + pages[0]["text"]
    assert strip_running_lines(pages)[0]["text"].startswith("Kính gửi")


def test_the_reranker_reads_the_heading_of_a_chunk_cut_from_the_middle_of_a_section():
    from app.reranker_service import rerank_passage
    hit = {"content": "Không truyền Mật khẩu qua email.", "metadata": {
        "title": "Chính sách an ninh thông tin", "section_path": ["ĐIỀU 4 QUY ĐỊNH", "3. Mật khẩu/ Passwords"]}}
    assert rerank_passage(hit).splitlines() == [
        "Chính sách an ninh thông tin › ĐIỀU 4 QUY ĐỊNH › 3. Mật khẩu/ Passwords", "Không truyền Mật khẩu qua email."]
    assert rerank_passage({"content": "Chỉ có nội dung."}) == "Chỉ có nội dung."


def test_a_section_named_after_the_topic_backs_its_clauses_even_with_other_words():
    from app.answer_policy import _with_section_backed
    query = "Quy định về quản lý mật khẩu của nhân viên gồm những gì?"

    def hit(chunk_id, section, score, authority=None):
        return {"chunk_id": chunk_id, "content": f"nội dung {chunk_id}", "rerank_score": score,
                "metadata": {"section_path": section, "authority": authority}}

    chosen = [{"chunk_id": "nq", "content": "x", "answer_window": "x"}]
    hits = [
        hit("pw1", ["ĐIỀU 4", "3. Mật khẩu/ Passwords"], 0.7),
        hit("pw2", ["ĐIỀU 4", "3. Mật khẩu/ Passwords"], -0.4),      # under the score bar
        hit("other", ["ĐIỀU 9", "Thiết bị di động"], 1.5),           # no shared word pair
        hit("law", ["Điều 3", "Mật khẩu"], 1.0, "tham_khao_ngoai"),   # external text is not added
    ]
    result = _with_section_backed(query, hits, chosen)
    assert [h["chunk_id"] for h in result] == ["nq", "pw1"]
    assert result[1]["answer_window"] == "nội dung pw1"
    assert _with_section_backed(query, hits, [{"chunk_id": "pw1"}])[0]["chunk_id"] == "pw1"


def test_ocr_reads_english_next_to_vietnamese_but_only_with_installed_languages(monkeypatch):
    from app import document_parser as parser
    from app.config import settings
    monkeypatch.setattr(parser, "_INSTALLED_LANGS", {"vie", "eng", "osd"})
    monkeypatch.setattr(settings, "OCR_LANG", "vie+eng")
    assert parser.ocr_lang() == "vie+eng"
    monkeypatch.setattr(parser, "_INSTALLED_LANGS", {"vie"})
    assert parser.ocr_lang() == "vie"
    monkeypatch.setattr(parser, "_INSTALLED_LANGS", {"deu"})
    assert parser.ocr_lang() == "vie"


def test_a_clause_that_differs_only_in_its_digits_is_not_a_running_line():
    from app.document_parser import strip_running_lines
    pages = [{"page": n, "text": f"Nội dung điều {n} của văn bản này nêu rõ phạm vi áp dụng\n"
                                 f"có hiệu lực kể từ ngày 01 tháng {n} năm 2026.\nTrang {n}/9"} for n in range(1, 10)]
    cleaned = strip_running_lines(pages)
    assert all("có hiệu lực kể từ ngày 01 tháng" in page["text"] for page in cleaned)
    assert all("Trang" not in page["text"] for page in cleaned)


def _scan(n, head, body_lines=6):
    body = "\n".join(f"Quy định số {k} áp dụng cho toàn bộ nhân viên của công ty ở trang {n}, không có ngoại lệ nào" for k in range(body_lines))
    return {"page": n, "text": f"{head}\n{body}\nTrang {n}/12"}


def test_a_running_header_is_removed_whichever_way_the_ocr_misread_it():
    from app.document_parser import strip_running_lines
    heads = ["Nội bộ / Use Only", "Nội bộ / ưernal Use Only", "Nội bộ / ưernal se Only", "Nội bộ / Use On\"?",
             "Nội bộ / OnÌy", "Nội bộ Use Only", "Nội bộ / Use Only", "Nội bộ / | Use"]
    cleaned = strip_running_lines([_scan(n + 1, head) for n, head in enumerate(heads)])
    assert all("Nội bộ" not in page["text"] and "Trang" not in page["text"] for page in cleaned)
    assert all(page["text"].count("Quy định số") == 6 for page in cleaned)


def test_headings_that_differ_in_a_number_are_not_one_running_line():
    from app.document_parser import strip_running_lines
    pages = [{"page": n, "text": f"Điều {n}. Quyền và nghĩa vụ của cổ đông\nNội dung điều {n} nêu rõ phạm vi áp dụng riêng của điều này\nDòng cuối {n}"}
             for n in range(1, 10)]
    cleaned = strip_running_lines(pages)
    assert all(page["text"].startswith(f"Điều {page['page']}.") for page in cleaned)


def test_a_running_header_glued_to_the_first_line_of_text_is_cut_off_it():
    from app.document_parser import strip_running_lines
    pages = [_scan(n, "Nội bộ / Use Only") for n in range(1, 9)]
    pages[2]["text"] = pages[2]["text"].replace(
        "Nội bộ / Use Only\n", "Nội bộ / ưernal Use Only Departnent: là một bộ phận chịu trách nhiệm về an toàn thông tin\n", 1)
    cleaned = strip_running_lines(pages)
    assert cleaned[2]["text"].startswith("Departnent: là một bộ phận")


def test_amending_passage_joins_the_amended_one():
    from app.rag_service import RAGService

    class Retriever:
        def amending_hits(self, ids, **_):
            return [{"chunk_id": i, "content": "new wording", "metadata": {}} for i in ids]

    service = RAGService.__new__(RAGService)
    service.retriever = Retriever()
    old = {"chunk_id": "c1", "metadata": {"amended_by": "a1"}}
    plain = {"chunk_id": "c2", "metadata": {}}
    out = service._with_amending_passages([old, plain])
    assert [hit["chunk_id"] for hit in out] == ["c1", "c2", "a1"]
    # Already selected, or nothing amended: unchanged.
    both = [old, {"chunk_id": "a1", "metadata": {}}]
    assert service._with_amending_passages(both) == both
    assert service._with_amending_passages([plain]) == [plain]
