"""Readers for documents that are not PDF: DOCX, XLSX, Markdown, HTML, TXT (ADR 0006).

These formats carry their structure in the file (heading styles, ``#`` lines,
``<h2>`` tags, sheets), so sections come from that structure instead of the
layout guesses PDF needs. Each reader returns the nodes AdaptiveChunker takes
(``text``, ``page``, ``section_path``) plus one "page" of plain text per
physical part: the whole file for DOCX/MD/HTML/TXT, one per sheet for XLSX.

Only the standard library is used. OOXML parts never contain a DOCTYPE, so one
is refused (entity expansion), and the unpacked size of a ZIP is capped.
"""

from __future__ import annotations

import re
import unicodedata
import zipfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Tuple
from xml.etree import ElementTree

from app.knowledge_graph.extract import pages_to_nodes

SUFFIXES = {".docx", ".xlsx", ".md", ".markdown", ".html", ".htm", ".txt"}

MAX_UNZIPPED_BYTES = 200 * 1024 * 1024
MAX_SHEET_ROWS = 20000
MAX_HEADING_CHARS = 160

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"

Node = Dict[str, object]
Page = Dict[str, object]


class UnsupportedDocument(ValueError):
    """The file cannot be read as the format its extension claims."""


def parse_document(path: str | Path, suffix: Optional[str] = None) -> Tuple[List[Page], List[Node]]:
    """Return (pages, nodes) for a non-PDF document."""
    path = Path(path)
    suffix = (suffix or path.suffix).lower()
    if suffix == ".docx":
        pages, nodes = _docx(path)
    elif suffix == ".xlsx":
        pages, nodes = _xlsx(path)
    elif suffix in {".md", ".markdown"}:
        pages, nodes = _markdown(_read_text(path))
    elif suffix in {".html", ".htm"}:
        pages, nodes = _html(_read_text(path))
    elif suffix == ".txt":
        text = _read_text(path)
        pages = [_page(1, text)]
        nodes = pages_to_nodes(pages)
    else:
        raise UnsupportedDocument(f"Định dạng {suffix} không được hỗ trợ.")
    pages = [page for page in pages if str(page["text"]).strip()]
    if not pages:
        raise UnsupportedDocument("Tệp không có nội dung văn bản.")
    # No heading anywhere (an unstyled Word file, a flat HTML page): fall back
    # to the heading rules used for PDF text (Chương/Điều, 1., 1.1, ...).
    if not any(node.get("section_path") for node in nodes):
        nodes = pages_to_nodes(pages)
    return pages, nodes


# --------------------------------------------------------------------------- text


def _read_text(path: Path) -> str:
    data = path.read_bytes()
    if b"\x00" in data[:4096]:
        raise UnsupportedDocument("Tệp văn bản chứa dữ liệu nhị phân.")
    for encoding in ("utf-8-sig", "cp1258"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = data.decode("utf-8", errors="replace")
    # cp1258 (and files from macOS) spell accents as combining marks; the
    # index and the queries use precomposed letters.
    return unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")


def _page(number: int, text: str) -> Page:
    return {"page": number, "text": text, "source": "native", "words": []}


class _Sections:
    """Turns a stream of (heading level | None, text) into chunker nodes."""

    def __init__(self, page: int = 1) -> None:
        self.page = page
        self.path: List[Tuple[int, str]] = []
        self.nodes: List[Node] = []
        self.lines: List[str] = []

    def heading(self, level: int, title: str) -> None:
        title = _clean(title)
        if not title:
            return
        self.path = [item for item in self.path if item[0] < level] + [(level, title[:MAX_HEADING_CHARS])]
        self._add(title)

    def text(self, text: str) -> None:
        text = _clean(text)
        if text:
            self._add(text)

    def _add(self, text: str) -> None:
        self.lines.append(text)
        self.nodes.append(
            {
                "text": text,
                "page": self.page,
                "section_path": [title for _, title in self.path],
                "block_type": "TEXT",
                "is_garbage": False,
            }
        )

    def page_text(self) -> str:
        return "\n".join(self.lines)


def _clean(text: str) -> str:
    return re.sub(r"[ \t\u00a0]+", " ", unicodedata.normalize("NFC", text or "")).strip()


def _table_rows(rows: List[List[str]]) -> List[str]:
    """One line per row; with a header row each value is labelled ("Cột: giá trị")
    so a row read alone still says what its numbers are."""
    rows = [[_clean(cell) for cell in row] for row in rows]
    rows = [row for row in rows if any(row)]
    if not rows:
        return []
    header = rows[0]
    labelled = len(rows) > 1 and all(header) and len(set(header)) == len(header)
    if not labelled:
        return [" | ".join(cell for cell in row if cell) for row in rows]
    lines = [" | ".join(header)]
    for row in rows[1:]:
        pairs = [f"{name}: {value}" for name, value in zip(header, row) if value]
        pairs += [value for value in row[len(header):] if value]
        lines.append("; ".join(pairs))
    return lines


# --------------------------------------------------------------------------- OOXML


def _zip_part(archive: zipfile.ZipFile, name: str) -> Optional[ElementTree.Element]:
    try:
        data = archive.read(name)
    except KeyError:
        return None
    if b"<!DOCTYPE" in data[:2048].upper():
        raise UnsupportedDocument("Tệp Office chứa khai báo DOCTYPE không hợp lệ.")
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as exc:
        raise UnsupportedDocument(f"Không đọc được {name}: {exc}") from exc


def _open_zip(path: Path) -> zipfile.ZipFile:
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise UnsupportedDocument("Tệp Office bị hỏng hoặc không phải DOCX/XLSX.") from exc
    if sum(item.file_size for item in archive.infolist()) > MAX_UNZIPPED_BYTES:
        archive.close()
        raise UnsupportedDocument("Tệp Office giải nén quá lớn.")
    return archive


_HEADING_NAME = re.compile(r"^(?:heading|tiêu đề|tieu de|title)\s*(\d)?$", re.IGNORECASE)


def _docx_heading_styles(archive: zipfile.ZipFile) -> Dict[str, int]:
    """styleId -> heading level, from the style name or its outline level."""
    styles = _zip_part(archive, "word/styles.xml")
    levels: Dict[str, int] = {}
    if styles is None:
        return levels
    for style in styles.iter(f"{_W}style"):
        style_id = style.get(f"{_W}styleId")
        if not style_id:
            continue
        name = style.find(f"{_W}name")
        match = _HEADING_NAME.match((name.get(f"{_W}val") if name is not None else "") or "")
        outline = style.find(f"{_W}pPr/{_W}outlineLvl")
        if match:
            # "Title" sits above Heading 1; "Heading" without a number is level 1.
            if match.group(1):
                levels[style_id] = int(match.group(1))
            else:
                levels[style_id] = 0 if match.group(0).lower().startswith("title") else 1
        elif outline is not None and (outline.get(f"{_W}val") or "").isdigit():
            levels[style_id] = int(outline.get(f"{_W}val")) + 1
    return levels


def _docx_paragraph_text(paragraph: ElementTree.Element) -> str:
    parts: List[str] = []
    for node in paragraph.iter():
        if node.tag == f"{_W}t" and node.text:
            parts.append(node.text)
        elif node.tag == f"{_W}tab":
            parts.append(" ")
        elif node.tag in (f"{_W}br", f"{_W}cr"):
            parts.append(" ")
    return "".join(parts)


def _docx_level(paragraph: ElementTree.Element, styles: Dict[str, int]) -> Optional[int]:
    properties = paragraph.find(f"{_W}pPr")
    if properties is None:
        return None
    outline = properties.find(f"{_W}outlineLvl")
    if outline is not None and (outline.get(f"{_W}val") or "").isdigit():
        level = int(outline.get(f"{_W}val"))
        return level + 1 if level < 9 else None
    style = properties.find(f"{_W}pStyle")
    if style is not None:
        return styles.get(style.get(f"{_W}val") or "")
    return None


def _docx_all_bold(paragraph: ElementTree.Element) -> bool:
    runs = [run for run in paragraph.iter(f"{_W}r") if "".join(t.text or "" for t in run.iter(f"{_W}t")).strip()]
    if not runs:
        return False
    for run in runs:
        bold = run.find(f"{_W}rPr/{_W}b")
        if bold is None or bold.get(f"{_W}val") in ("0", "false"):
            return False
    return True


def _docx(path: Path) -> Tuple[List[Page], List[Node]]:
    with _open_zip(path) as archive:
        body = _zip_part(archive, "word/document.xml")
        if body is None:
            raise UnsupportedDocument("Tệp DOCX thiếu word/document.xml.")
        styles = _docx_heading_styles(archive)
    root = body.find(f"{_W}body")
    blocks = list(root) if root is not None else []
    styled = any(
        child.tag == f"{_W}p" and _docx_level(child, styles) is not None and _docx_paragraph_text(child).strip()
        for child in blocks
    )
    sections = _Sections()
    for child in blocks:
        if child.tag == f"{_W}p":
            text = _docx_paragraph_text(child)
            level = _docx_level(child, styles)
            # Files without heading styles often mark headings bold only.
            if level is None and not styled and _docx_all_bold(child) and _is_short_title(text):
                level = 1
            if level is not None and _is_short_title(text):
                sections.heading(max(level, 0), text)
            else:
                list_item = child.find(f"{_W}pPr/{_W}numPr") is not None
                sections.text(("- " if list_item and text.strip() else "") + text)
        elif child.tag == f"{_W}tbl":
            rows = [
                [" ".join(_docx_paragraph_text(p) for p in cell.iter(f"{_W}p")) for cell in row.findall(f"{_W}tc")]
                for row in child.iter(f"{_W}tr")
            ]
            for line in _table_rows(rows):
                sections.text(line)
    return [_page(1, sections.page_text())], sections.nodes


def _is_short_title(text: str) -> bool:
    text = _clean(text)
    return 0 < len(text) <= MAX_HEADING_CHARS and not text.endswith((".", ";", ","))


def _column(reference: str) -> int:
    index = 0
    for char in reference:
        if not char.isalpha():
            break
        index = index * 26 + (ord(char.upper()) - 64)
    return max(index - 1, 0)


def _xlsx(path: Path) -> Tuple[List[Page], List[Node]]:
    pages: List[Page] = []
    nodes: List[Node] = []
    with _open_zip(path) as archive:
        shared: List[str] = []
        strings = _zip_part(archive, "xl/sharedStrings.xml")
        if strings is not None:
            for item in strings.findall(f"{_S}si"):
                shared.append("".join(t.text or "" for t in item.iter(f"{_S}t")))
        workbook = _zip_part(archive, "xl/workbook.xml")
        rels = _zip_part(archive, "xl/_rels/workbook.xml.rels")
        if workbook is None:
            raise UnsupportedDocument("Tệp XLSX thiếu xl/workbook.xml.")
        targets = {
            rel.get("Id"): rel.get("Target") or ""
            for rel in (rels.findall(f"{_PKG_REL}Relationship") if rels is not None else [])
        }
        for number, sheet in enumerate(workbook.iter(f"{_S}sheet"), start=1):
            if sheet.get("state") in ("hidden", "veryHidden"):
                continue
            name = sheet.get("name") or f"Sheet {number}"
            target = targets.get(sheet.get(f"{_R}id"), f"worksheets/sheet{number}.xml")
            part = target.lstrip("/") if target.startswith("/") else str(PurePosixPath("xl") / target)
            data = _zip_part(archive, part)
            if data is None:
                continue
            rows: List[List[str]] = []
            for row in data.iter(f"{_S}row"):
                if len(rows) >= MAX_SHEET_ROWS:
                    break
                values: Dict[int, str] = {}
                for cell in row.findall(f"{_S}c"):
                    kind = cell.get("t")
                    if kind == "inlineStr":
                        value = "".join(t.text or "" for t in cell.iter(f"{_S}t"))
                    else:
                        raw = cell.find(f"{_S}v")
                        value = raw.text if raw is not None and raw.text else ""
                        if kind == "s" and value.isdigit() and int(value) < len(shared):
                            value = shared[int(value)]
                        elif kind == "b":
                            value = "TRUE" if value == "1" else "FALSE"
                    if value.strip():
                        values[_column(cell.get("r") or "")] = value
                if values:
                    width = max(values) + 1
                    rows.append([values.get(index, "") for index in range(width)])
            sections = _Sections(page=number)
            sections.heading(1, name)
            for line in _table_rows(rows):
                sections.text(line)
            pages.append(_page(number, sections.page_text()))
            nodes.extend(sections.nodes)
    return pages, nodes


# --------------------------------------------------------------------------- Markdown


_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_MD_SETEXT = re.compile(r"^(=+|-+)\s*$")
_MD_TABLE_RULE = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")
_MD_INLINE = [
    (re.compile(r"!\[([^\]]*)\]\([^)]*\)"), r"\1"),
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),
    (re.compile(r"(\*\*|__)(.+?)\1"), r"\2"),
    (re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])"), r"\1"),
    (re.compile(r"`([^`]+)`"), r"\1"),
]


def _md_inline(text: str) -> str:
    for pattern, replacement in _MD_INLINE:
        text = pattern.sub(replacement, text)
    return text


def _markdown(text: str) -> Tuple[List[Page], List[Node]]:
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":  # YAML front matter
        for index in range(1, len(lines)):
            if lines[index].strip() in ("---", "..."):
                lines = lines[index + 1:]
                break
    sections = _Sections()
    paragraph: List[str] = []
    table: List[List[str]] = []
    fence: Optional[str] = None
    code: List[str] = []

    def flush() -> None:
        if paragraph:
            sections.text(_md_inline(" ".join(paragraph)))
            paragraph.clear()
        if table:
            for line in _table_rows([[_md_inline(cell) for cell in row] for row in table]):
                sections.text(line)
            table.clear()

    for index, raw in enumerate(lines):
        line = raw.rstrip()
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith(fence):
                sections.text("\n".join(code))
                code.clear()
                fence = None
            else:
                code.append(line)
            continue
        if stripped.startswith(("```", "~~~")):
            flush()
            fence = stripped[:3]
            continue
        heading = _MD_HEADING.match(stripped)
        if heading:
            flush()
            sections.heading(len(heading.group(1)), _md_inline(heading.group(2)))
            continue
        if paragraph and _MD_SETEXT.match(stripped) and len(paragraph) == 1:
            title = paragraph.pop()
            flush()
            sections.heading(1 if stripped.startswith("=") else 2, _md_inline(title))
            continue
        if stripped.startswith("|") or (table and "|" in stripped):
            if paragraph:
                flush()
            if not _MD_TABLE_RULE.match(stripped):
                table.append([cell.strip() for cell in stripped.strip("|").split("|")])
            continue
        if not stripped:
            flush()
            continue
        if re.match(r"^([-*+]|\d+[.)])\s+", stripped):
            flush()
            paragraph.append(re.sub(r"^([-*+])\s+", "- ", stripped))
            continue
        if table:
            flush()
        paragraph.append(stripped.lstrip("> ").strip() if stripped.startswith(">") else stripped)
    if code:
        sections.text("\n".join(code))
    flush()
    return [_page(1, sections.page_text())], sections.nodes


# --------------------------------------------------------------------------- HTML


class _HtmlReader(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg", "nav", "footer", "head", "button", "form"}
    BLOCK = {"p", "div", "section", "article", "main", "li", "dt", "dd", "blockquote", "pre",
             "figcaption", "caption", "br", "hr", "header", "aside"}
    HEADINGS = {f"h{level}": level for level in range(1, 7)}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.sections = _Sections()
        self.buffer: List[str] = []
        self.skip_depth = 0
        self.heading: Optional[int] = None
        self.list_item = False
        self.table: Optional[List[List[str]]] = None
        self.cell: Optional[List[str]] = None

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self.SKIP:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag == "table":
            self._flush()
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.table.append([])
        elif tag in ("td", "th") and self.table is not None:
            self.cell = []
        elif tag in self.HEADINGS:
            self._flush()
            self.heading = self.HEADINGS[tag]
        elif tag in self.BLOCK:
            self._flush()
            self.list_item = tag == "li"

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP:
            self.skip_depth = max(self.skip_depth - 1, 0)
            return
        if self.skip_depth:
            return
        if tag in ("td", "th") and self.cell is not None and self.table is not None:
            if not self.table:
                self.table.append([])
            self.table[-1].append(" ".join(self.cell))
            self.cell = None
        elif tag == "table" and self.table is not None:
            for line in _table_rows(self.table):
                self.sections.text(line)
            self.table = None
        elif tag in self.HEADINGS and self.heading is not None:
            self.sections.heading(self.heading, " ".join(self.buffer))
            self.buffer.clear()
            self.heading = None
        elif tag in self.BLOCK:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self.skip_depth or not data.strip():
            return
        if self.cell is not None:
            self.cell.append(data.strip())
        else:
            self.buffer.append(data.strip())

    def _flush(self) -> None:
        if self.heading is not None:
            return
        text = " ".join(self.buffer)
        self.buffer.clear()
        if text.strip():
            self.sections.text(("- " if self.list_item else "") + text)
        self.list_item = False

    def close(self) -> None:
        super().close()
        self.heading = None
        self._flush()


def _html(text: str) -> Tuple[List[Page], List[Node]]:
    reader = _HtmlReader()
    reader.feed(text)
    reader.close()
    sections = reader.sections
    return [_page(1, sections.page_text())], sections.nodes


def supported(filename: str) -> bool:
    return Path(filename or "").suffix.lower() in SUFFIXES

