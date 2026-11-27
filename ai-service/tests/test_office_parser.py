import unicodedata
import zipfile

import pytest

from app.api.v1.extract import build_extract_chunks
from app.office_parser import UnsupportedDocument, parse_document, supported

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _docx(path, body, styles=""):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", f"<w:document {W}><w:body>{body}</w:body></w:document>")
        archive.writestr("word/styles.xml", f"<w:styles {W}>{styles}</w:styles>")
    return path


def _p(text, style=None, bold=False, numbered=False):
    props = ""
    if style or numbered:
        props = "<w:pPr>"
        if style:
            props += f'<w:pStyle w:val="{style}"/>'
        if numbered:
            props += '<w:numPr><w:ilvl w:val="0"/></w:numPr>'
        props += "</w:pPr>"
    run_props = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return f"<w:p>{props}<w:r>{run_props}<w:t>{text}</w:t></w:r></w:p>"


HEADING_STYLES = (
    '<w:style w:styleId="Heading1"><w:name w:val="heading 1"/></w:style>'
    '<w:style w:styleId="Heading2"><w:name w:val="heading 2"/></w:style>'
)


def test_docx_sections_follow_heading_styles(tmp_path):
    path = _docx(
        tmp_path / "vpn.docx",
        _p("Hướng dẫn kết nối VPN", "Heading1")
        + _p("Bước chuẩn bị", "Heading2")
        + _p("Cài phần mềm FortiClient từ cổng nội bộ.")
        + _p("Đăng nhập", "Heading2")
        + _p("Mở FortiClient", numbered=True)
        + _p("Nhập tài khoản và mã MFA", numbered=True),
        HEADING_STYLES,
    )
    pages, nodes = parse_document(path)
    assert [page["page"] for page in pages] == [1]
    body = [node for node in nodes if "FortiClient từ" in node["text"]][0]
    assert body["section_path"] == ["Hướng dẫn kết nối VPN", "Bước chuẩn bị"]
    steps = [node["text"] for node in nodes if node["section_path"][-1:] == ["Đăng nhập"]]
    assert "- Mở FortiClient" in steps and "- Nhập tài khoản và mã MFA" in steps

    chunks = build_extract_chunks(pages, nodes)
    login = [chunk for chunk in chunks if chunk.sectionPath[-1:] == ["Đăng nhập"]][0]
    assert "mã MFA" in login.content and "FortiClient từ" not in login.content


def test_docx_table_rows_are_labelled_with_the_header(tmp_path):
    table = (
        "<w:tbl>"
        "<w:tr><w:tc>" + _p("Mức độ") + "</w:tc><w:tc>" + _p("Thời gian phản hồi") + "</w:tc></w:tr>"
        "<w:tr><w:tc>" + _p("P1") + "</w:tc><w:tc>" + _p("15 phút") + "</w:tc></w:tr>"
        "</w:tbl>"
    )
    path = _docx(tmp_path / "sla.docx", _p("Cam kết dịch vụ", "Heading1") + table, HEADING_STYLES)
    _, nodes = parse_document(path)
    assert any(node["text"] == "Mức độ: P1; Thời gian phản hồi: 15 phút" for node in nodes)


def test_docx_without_styles_uses_bold_lines_as_headings(tmp_path):
    path = _docx(
        tmp_path / "plain.docx",
        _p("Quy trình cấp laptop", bold=True) + _p("Nhân viên mới gửi yêu cầu qua helpdesk."),
    )
    _, nodes = parse_document(path)
    assert nodes[-1]["section_path"] == ["Quy trình cấp laptop"]


def test_unstyled_docx_falls_back_to_article_headings(tmp_path):
    path = _docx(
        tmp_path / "rule.docx",
        _p("Điều 1. Phạm vi điều chỉnh") + _p("Quy chế này áp dụng cho toàn công ty.")
        + _p("Điều 2. Đối tượng áp dụng") + _p("Mọi nhân viên chính thức."),
    )
    _, nodes = parse_document(path)
    article_two = [node for node in nodes if node["text"] == "Mọi nhân viên chính thức."][0]
    assert any("Điều 2" in title for title in article_two["section_path"])


def test_docx_doctype_is_refused(tmp_path):
    path = tmp_path / "bomb.docx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", '<!DOCTYPE x [<!ENTITY a "aaaa">]><x>&a;</x>')
    with pytest.raises(UnsupportedDocument):
        parse_document(path)


def test_non_zip_docx_is_refused(tmp_path):
    path = tmp_path / "fake.docx"
    path.write_bytes(b"not a zip at all")
    with pytest.raises(UnsupportedDocument):
        parse_document(path)


S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def test_xlsx_one_part_per_sheet_with_labelled_rows(tmp_path):
    path = tmp_path / "kpi.xlsx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "xl/workbook.xml",
            f'<workbook {S} {R}><sheets>'
            '<sheet name="KPI Marketing" sheetId="1" r:id="rId1"/>'
            '<sheet name="An" sheetId="2" r:id="rId2" state="hidden"/>'
            "</sheets></workbook>",
        )
        archive.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Target="worksheets/sheet2.xml"/></Relationships>',
        )
        archive.writestr(
            "xl/sharedStrings.xml",
            f"<sst {S}><si><t>Chỉ số</t></si><si><t>Mục tiêu</t></si><si><t>Tỷ lệ chuyển đổi</t></si></sst>",
        )
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            f"<worksheet {S}><sheetData>"
            '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
            '<row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2"><v>0.035</v></c></row>'
            "</sheetData></worksheet>",
        )
        archive.writestr("xl/worksheets/sheet2.xml", f"<worksheet {S}><sheetData/></worksheet>")
    pages, nodes = parse_document(path)
    assert [page["page"] for page in pages] == [1]
    row = [node for node in nodes if "Tỷ lệ" in node["text"]][0]
    assert row["text"] == "Chỉ số: Tỷ lệ chuyển đổi; Mục tiêu: 0.035"
    assert row["section_path"] == ["KPI Marketing"]


def test_markdown_headings_lists_tables_and_code(tmp_path):
    path = tmp_path / "onboarding.md"
    path.write_text(
        "---\ntitle: x\n---\n"
        "# Onboarding IT\n\nChào mừng **bạn** đến với [công ty](http://x).\n\n"
        "## Tài khoản\n\n1. Đổi mật khẩu lần đầu\n2. Bật MFA\n\n"
        "| Hệ thống | Liên hệ |\n|---|---|\n| Email | helpdesk |\n\n"
        "```\nssh user@host\n```\n",
        encoding="utf-8",
    )
    _, nodes = parse_document(path)
    texts = {node["text"]: node["section_path"] for node in nodes}
    assert texts["Chào mừng bạn đến với công ty."] == ["Onboarding IT"]
    assert texts["1. Đổi mật khẩu lần đầu"] == ["Onboarding IT", "Tài khoản"]
    assert texts["Hệ thống: Email; Liên hệ: helpdesk"] == ["Onboarding IT", "Tài khoản"]
    assert "ssh user@host" in texts
    assert "title: x" not in texts


def test_html_skips_scripts_and_navigation(tmp_path):
    path = tmp_path / "policy.html"
    path.write_text(
        "<html><head><title>T</title><script>alert(1)</script></head><body>"
        "<nav>Trang chủ | Liên hệ</nav><h1>Chính sách mật khẩu</h1>"
        "<p>Mật khẩu tối thiểu <b>12</b> ký tự.</p><ul><li>Đổi sau 90 ngày</li></ul>"
        "<h2>Ngoại lệ</h2><p>Tài khoản dịch vụ do IT quản lý.</p></body></html>",
        encoding="utf-8",
    )
    _, nodes = parse_document(path)
    texts = {node["text"]: node["section_path"] for node in nodes}
    assert texts["Mật khẩu tối thiểu 12 ký tự."] == ["Chính sách mật khẩu"]
    assert texts["- Đổi sau 90 ngày"] == ["Chính sách mật khẩu"]
    assert texts["Tài khoản dịch vụ do IT quản lý."] == ["Chính sách mật khẩu", "Ngoại lệ"]
    assert not any("alert" in text or "Trang chủ" in text for text in texts)


def test_txt_in_legacy_vietnamese_encoding(tmp_path):
    path = tmp_path / "note.txt"
    text = "Điều 1. Giờ làm việc\nTừ 8 giờ đến 17 giờ."
    # cp1258 has ê, ơ, ư... but writes the tone as a separate combining mark.
    encoded = b""
    for char in text:
        try:
            encoded += char.encode("cp1258")
        except UnicodeEncodeError:
            decomposed = unicodedata.normalize("NFD", char)
            tones = "̣̀́̃̉"
            base = "".join(mark for mark in decomposed if mark not in tones)
            tone = "".join(mark for mark in decomposed if mark in tones)
            encoded += unicodedata.normalize("NFC", base).encode("cp1258") + tone.encode("cp1258")
    path.write_bytes(encoded)
    pages, nodes = parse_document(path)
    assert "Giờ làm việc" in pages[0]["text"]
    assert any(node["text"].startswith("Từ 8 giờ") for node in nodes)


def test_binary_text_file_is_refused(tmp_path):
    path = tmp_path / "x.txt"
    path.write_bytes(b"MZ\x00\x00binary")
    with pytest.raises(UnsupportedDocument):
        parse_document(path)


def test_supported_suffixes():
    assert supported("a.DOCX") and supported("b.md") and supported("c.htm")
    assert not supported("d.exe") and not supported("e.pdf")
