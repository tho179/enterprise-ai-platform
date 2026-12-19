"""Turn a PDF or a web page into the node/chunk/entity record used by Neo4j."""
from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from app.adaptive_chunker import AdaptiveChunker
    from app.document_parser import extract_text_from_pdf
except ImportError:  # scripts run with ai-service/ on sys.path
    from adaptive_chunker import AdaptiveChunker
    from document_parser import extract_text_from_pdf

from . import ontology
from .ids import chunk_id, document_id, entity_id, fold, fold_keep_length, sha1_text

# Case-sensitive on purpose: "phần vốn góp" and "điều lệ." are ordinary text.
# Lowercase l is kept because OCR reads "Điều 1" as "Điều l".
HEADING_RE = re.compile(
    r"^(CHƯƠNG|Chương|PHẦN|Phần|MỤC|Mục|ĐIỀU|Điều)\s+([IVXLC]+|l|\d+)(?![^\W\d_])\s*[\.:\-–]?\s*(.*)$"
)
# Policy documents number their sections instead: "VI. HIỆU LỰC", "5.1 QUY TRÌNH".
NUMBERED_HEADING_RE = re.compile(r"^((?:[IVX]+\.)|(?:\d+(?:\.\d+)*\.?))\s+(\S.*)$")
# Bilingual policies title their sub-sections "3. Mật khẩu/ Passwords" inside an
# Điều. The English half (plain ASCII, capitalised) tells them apart from a
# clause such as "1. Người lao động/ người sử dụng lao động có quyền ...".
BILINGUAL_HEADING_RE = re.compile(
    r"^(\d{1,2}(?:\.\d{1,2})*)\.?\s+([A-ZÀ-ỸĐ][^/.;:]{1,80}?)\s*/\s*([A-Z][A-Za-z0-9 ,&()'\-]{1,80})$"
)
ARTICLE_RE = re.compile(r"\bĐiều\s+(\d{1,3})\b", re.IGNORECASE)
DATE_RE = re.compile(r"\bngày\s+(\d{1,2})[/-](\d{1,2})[/-](\d{4})", re.IGNORECASE)
# "Kỷ luật lao động" (labour discipline) is not the "Luật Lao động" statute.
LAW_RE = re.compile(r"(?<![Kk]ỷ )(?<!KỶ )\b(Bộ luật|Luật)\s+([^\W\d_]+(?:\s+[^\W\d_]+)?)")
# OCR and line breaks split "155/2020/NĐ-CP" into "155/2020/NĐ- CP".
DECREE_RE = re.compile(
    r"\b(Nghị định|Thông tư)\s+(?:số\s+)?(\d+/\d{4}/[^\s,.;)]*-\s?[A-ZĐ]{2,}|\d+/\d{4}/[^\s,.;)]+)",
    re.IGNORECASE,
)
HEADING_TITLE_RE = re.compile(
    r"^(?:CHƯƠNG|Chương|PHẦN|Phần|MỤC|Mục|ĐIỀU|Điều)\s+(?:[IVXLC]+|l|\d+)(?![^\W\d_])\s*[\.:\-–]*\s*(.+)$",
)
ARTICLE_HEADING_RE = re.compile(r"^\s*(?:ĐIỀU|Điều)\s+(\d{1,3})\b")
EXTERNAL_LAW_RE = re.compile(r"Bộ luật|Luật|Nghị định|Thông tư")

# Domain knowledge (aliases, English names, law gazetteer, method confidence,
# local entity types, stopwords) lives in the knowledge base, not here:
# 00_ontology.cypher, read through ontology.get(). This module only holds the
# lexical machinery (regexes) that applies that knowledge to text.


def _alias_pattern(alias: str) -> re.Pattern:
    return re.compile(rf"(?<!\w){re.escape(alias.casefold())}(?!\w)")


@dataclass(frozen=True)
class _Matchers:
    """Regex rules compiled from one ontology snapshot."""

    alias_rules: Tuple[tuple, ...]        # (canonical, kind, method, pattern, on_folded, excluded_after)
    law_patterns: Tuple[tuple, ...]       # (name, pattern) longest first
    canonical_forms: Dict[str, frozenset]     # canonical -> folded Vietnamese forms
    confidence: Dict[str, float]
    law_stopwords: frozenset
    local_types: Tuple[str, ...]


_compiled: Dict[int, _Matchers] = {}


def _matchers() -> _Matchers:
    onto = ontology.get()
    cached = _compiled.get(id(onto))
    if cached is not None:
        return cached
    rules: List[tuple] = []
    forms: Dict[str, set] = {}
    for row in onto.aliases:
        canonical, kind, alias = row["canonical"], row["type"], row["alias"]
        vi_forms = forms.setdefault(canonical, {fold(canonical)})
        if row["lang"] == "vi":
            vi_forms.add(fold(alias))
        excluded = row["excluded_after"]
        if row["lang"] == "en":
            rules.append((canonical, kind, "alias_en", _alias_pattern(alias), False, excluded))
        elif row["kind"] == "abbrev":
            rules.append((canonical, kind, "alias_abbrev", _alias_pattern(alias), False, excluded))
        else:
            rules.append((canonical, kind, "alias_full", _alias_pattern(alias), False, excluded))
            # OCR drops or swaps diacritics ("Vôn điều lệ", "cô phân"): match
            # the accent-free form too, at a lower confidence.
            rules.append((canonical, kind, "alias_folded", _alias_pattern(fold(alias)), True, excluded))
    # Matched on accent-free text; "," in a name may be absent after OCR.
    laws = tuple(
        (name, re.compile(r"(?<!\w)" + r",?\s+".join(map(re.escape, fold(name).replace(",", "").split())) + r"(?!\w)"))
        for name in sorted(onto.gazetteer, key=len, reverse=True)
    )
    matchers = _Matchers(
        alias_rules=tuple(rules),
        law_patterns=laws,
        canonical_forms={name: frozenset(values) for name, values in forms.items()},
        confidence=dict(onto.confidence),
        law_stopwords=frozenset(onto.lexicon("law_stopwords")),
        local_types=tuple(onto.local_types),
    )
    _compiled.clear()
    _compiled[id(onto)] = matchers
    return matchers


def local_entity_types() -> Tuple[str, ...]:
    """Numbered types (articles, dates) that repeat in every document."""
    return _matchers().local_types


def _is_heading(line: str) -> bool:
    match = HEADING_RE.match(line)
    # "Điều 51 của Điều lệ này..." is a sentence that happens to start the line.
    return bool(match) and not match.group(3)[:1].islower()


def _heading_level(match: re.Match) -> int:
    word = match.group(1).upper()
    if word in ("CHƯƠNG", "PHẦN"):
        return 1
    if word == "MỤC":
        return 2
    return 3


def _numbered_heading_level(line: str) -> Optional[int]:
    """Level of an uppercase numbered title; None for ordinary numbered clauses."""
    match = NUMBERED_HEADING_RE.match(line)
    if not match:
        return None
    title = match.group(2)
    letters = [char for char in title if char.isalpha()]
    if len(title.split()) < 2 or len(letters) < 6 or not all(char.isupper() for char in letters):
        return None
    number = match.group(1).rstrip(".")
    return 1 if not number[0].isdigit() else number.count(".") + 2


def _bilingual_heading_level(line: str) -> Optional[int]:
    """Level of a "N. Tiêu đề / English Title" sub-section: below Điều (3)."""
    match = BILINGUAL_HEADING_RE.match(line.strip())
    if not match or len(match.group(2).split()) > 12 or len(match.group(3).split()) > 10:
        return None
    return 4 + match.group(1).count(".")


def _level_of(page_text: str, use_numbered: bool, block: str) -> Optional[int]:
    if _is_heading(block):
        return _heading_level(HEADING_RE.match(block))
    bilingual = _bilingual_heading_level(block)
    if bilingual is not None:
        return bilingual
    return _numbered_heading_level(block) if use_numbered else None


_TITLE_NUMBER_RE = re.compile(r"^(?:([IVX]+)\.|(\d{1,2}(?:\.\d{1,2})+)\.?|(\d{1,2})\.{1,2})\s+(\S.*)$")
_ROMAN = {"I": 1, "V": 5, "X": 10}
MAX_TITLE_WORDS = 15
MAX_TITLE_CHARS = 90
MAX_NUMBER_GAP = 3  # OCR loses a title now and then


def _title_number(line: str) -> Optional[Tuple[Tuple[str, ...], int, str]]:
    """("2.1 Đối tượng") -> (("2",), 1, "Đối tượng"): parent number, own number, title."""
    match = _TITLE_NUMBER_RE.match(line)
    if not match:
        return None
    roman, dotted, single, title = match.groups()
    if roman:
        values = [_ROMAN[char] for char in roman]
        number = sum(-v if v < max(values[i:]) else v for i, v in enumerate(values))
        return ("roman",), number, title
    parts = (dotted or single).split(".")
    return tuple(parts[:-1]), int(parts[-1]), title


def _depth(parent: Tuple[str, ...]) -> int:
    return 1 if parent == ("roman",) else len(parent) + 2


def _numbered_titles(pages: List[Dict[str, Any]]) -> Dict[Tuple[int, int], int]:
    """(page index, line index) -> level of titles in ordinary case ("2. Phạm vi áp dụng").

    Nothing in such a line tells it from a list item, so its place does: text
    follows it, it is not in a run of numbered lines, and its number continues
    the numbers of the titles before it.
    """
    lines = [
        (page_index, line_index, raw.strip())
        for page_index, page in enumerate(pages)
        for line_index, raw in enumerate((page.get("text") or "").splitlines())
        if raw.strip()
    ]
    found: Dict[Tuple[int, int], int] = {}
    last: Dict[Tuple[str, ...], int] = {}

    def has_body(position: int) -> bool:
        """Text follows, directly or under deeper titles ("2. Phạm vi", "2.1 Đối tượng")."""
        title = lines[position][2]
        depth = _depth(_title_number(title)[0])
        for _, _, line in lines[position + 1:]:
            numbered = _title_number(line)
            if numbered is None:
                # Lower case right after the line: a sentence that goes on.
                return title.endswith(":") or line != lines[position + 1][2] or not line[:1].islower()
            if _depth(numbered[0]) <= depth:
                return False
            depth = _depth(numbered[0])
        return False

    def level_under_found(parent: Tuple[str, ...]) -> int:
        """Depth, raised to its first ancestor that was not found: "4.1" without
        a "4." must not be filed under "3."."""
        if parent != ("roman",):
            for count in range(len(parent)):
                if last.get(parent[:count]) != int(parent[count]):
                    return _depth(parent[:count])
        return _depth(parent)

    in_list = False  # the line before is a numbered line that is not a title
    for position, (page_index, line_index, line) in enumerate(lines):
        numbered = _title_number(line)
        if numbered is None:
            in_list = False
            continue
        parent, number, title = numbered
        level = _numbered_heading_level(line)
        if level is not None or _bilingual_heading_level(line) is not None:
            # A title by its own look: only its place among the others is set here.
            level = found[(page_index, line_index)] = level_under_found(parent)
        if level is None and (number == 1 or not in_list):
            if (
                has_body(position)
                and title[:1].isupper()
                and len(title) <= MAX_TITLE_CHARS
                and len(title.split()) <= MAX_TITLE_WORDS
                and not title.endswith((".", ";", ","))
                and not _TOC_LEADER_RE.search(title)
                and last.get(parent, 0) < number <= last.get(parent, 0) + MAX_NUMBER_GAP
            ):
                level = found[(page_index, line_index)] = level_under_found(parent)
        in_list = level is None
        if level is not None:
            if parent == ("roman",):
                last.clear()  # "1." starts again under each "II."
            last[parent] = number
    return found


def _blocks(text: str, titles: Optional[Dict[int, int]] = None) -> List[Tuple[str, Optional[int]]]:
    """Split page text into headings and paragraphs without losing line joins.

    titles: line index -> level, from _numbered_titles; returned with its block.
    """
    blocks: List[Tuple[str, Optional[int]]] = []
    buffer: List[str] = []
    for index, raw in enumerate((text or "").splitlines()):
        line = raw.strip()
        title_level = (titles or {}).get(index)
        if not line:
            if buffer:
                blocks.append((" ".join(buffer), None))
                buffer = []
            continue
        if title_level is not None or _is_heading(line) or _numbered_heading_level(line) is not None or _bilingual_heading_level(line) is not None:
            if buffer:
                blocks.append((" ".join(buffer), None))
                buffer = []
            blocks.append((line, title_level))
        else:
            buffer.append(line)
    if buffer:
        blocks.append((" ".join(buffer), None))
    return blocks


# A contents page is told from its lines. Dots alone are no sign of one: a form
# ("Họ tên: ......"), "v.v....." or a list of special characters has them too, and
# the rest of such a page used to be dropped with them.
_TOC_LEADER_RE = re.compile(r"(?:\.{4,}|…{2,}|_{4,}|-{4,})")
_TOC_TITLE_RE = re.compile(r"(?i)^\W*(?:mục lục|muc luc|(?:table of )?contents)\W*$")
_TOC_WORDS_RE = re.compile(r"(?i)\b(?:mục lục|muc luc|contents)\b")
_TOC_ENTRY_RE = re.compile(r"(?i)^\W*(?:chương|phần|mục|điều|phụ lục|chapter|section|appendix)\b")
_TOC_PAGE_NUMBER_RE = re.compile(r"(?:\.{4,}|…{2,}|_{4,}|-{4,})[\s.…]*\d{1,3}\W*$")
_TOC_END_RE = re.compile(r"(?i)^(chương\s+[i1vxlcdm\d]|phần\s+[i1vxlcdm\d]|điều\s+1[\.\:\-])")


def _is_contents_page(text: str, after_contents: bool) -> bool:
    """Whether the page is (part of) a table of contents.

    after_contents: the page before was one, so fewer signs are enough.
    """
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    if any(_TOC_TITLE_RE.match(line) for line in lines):
        return True
    leaders = [line for line in lines if _TOC_LEADER_RE.search(line)]
    numbered = sum(bool(_TOC_PAGE_NUMBER_RE.search(line)) for line in leaders)
    if after_contents:
        return numbered >= 1 or len(leaders) >= 3
    entries = sum(bool(_TOC_ENTRY_RE.match(line)) for line in leaders)
    return len(leaders) >= 3 and (numbered >= 3 or entries >= 3)


def pages_to_nodes(pages: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Build the structure-aware nodes consumed by AdaptiveChunker."""
    pages = list(pages)
    # A document with Chương/Điều keeps numbered clauses as body text.
    use_numbered = not any(
        _is_heading(line.strip())
        for page in pages
        for line in (page.get("text") or "").splitlines()
    )
    titles = _numbered_titles(pages) if use_numbered else {}
    nodes: List[Dict[str, Any]] = []
    section: List[tuple] = []  # (level, title), shallowest first
    contents_page = False
    for page_index, page in enumerate(pages):
        contents_page = _is_contents_page(page.get("text", ""), contents_page)
        page_titles = {line: level for (index, line), level in titles.items() if index == page_index}
        blocks = _blocks(page.get("text", ""), page_titles)
        entries = [
            index for index, (block, _) in enumerate(blocks)
            if contents_page and (_TOC_LEADER_RE.search(block) or _TOC_WORDS_RE.search(block))
        ]
        in_toc = False
        for index, (block, title_level) in enumerate(blocks):
            if entries and index == entries[0]:
                in_toc = True
            elif in_toc and index > entries[-1] and _TOC_END_RE.match(block):
                in_toc = False  # the body starts on the same page

            if in_toc:
                nodes.append(
                    {
                        "text": block,
                        "page": int(page.get("page", 1)),
                        "section_path": [title for _, title in section],
                        "block_type": "TOC",
                        "is_garbage": True,
                    }
                )
                continue

            level = title_level
            if level is None:
                level = _level_of(page.get("text", ""), use_numbered, block)
            if level is not None:
                section = [item for item in section if item[0] < level] + [(level, block[:160])]
            nodes.append(
                {
                    "text": block,
                    "page": int(page.get("page", 1)),
                    "section_path": [title for _, title in section],
                    "block_type": "TEXT",
                    "is_garbage": False,
                }
            )
    return nodes


def _add(found: Dict[str, Dict[str, Any]], name: str, kind: str, method: str) -> None:
    """Keep one record per entity, with the most reliable method that found it.

    The confidence of each method is ExtractionMethod.confidence in the KB."""
    eid = entity_id(name, kind)
    confidence = _matchers().confidence[method]
    if eid not in found or found[eid]["confidence"] < confidence:
        found[eid] = {
            "entity_id": eid,
            "name": name,
            "type": kind,
            "confidence": confidence,
            "method": method,
        }


def extract_entities(text: str) -> List[Dict[str, Any]]:
    """Rule-based NER with a confidence per mention.

    Numbers are normalised ("Điều 07" -> "Điều 7", "05/03/2020" -> "5/3/2020")
    so the same article or date maps to one entity across documents.
    """
    text = text or ""
    matchers = _matchers()
    lowered = text.casefold()
    folded = fold(text)
    found: Dict[str, Dict[str, Any]] = {}

    for match in ARTICLE_RE.finditer(text):
        _add(found, f"Điều {int(match.group(1))}", "dieu_khoan", "regex_article")

    for canonical, kind, method, pattern, on_folded, excluded in matchers.alias_rules:
        haystack = folded if on_folded else lowered
        for match in pattern.finditer(haystack):
            before = fold(haystack[max(0, match.start() - 12):match.start()])
            if any(before.endswith(prefix + " ") or before.endswith(prefix) for prefix in excluded):
                continue
            _add(found, canonical, kind, method)
            break

    for match in DATE_RE.finditer(text):
        day, month, year = (int(group) for group in match.groups())
        _add(found, f"{day}/{month}/{year}", "moc_thoi_gian", "regex_date")

    covered: List[tuple] = []
    aligned = fold_keep_length(text)
    for name, pattern in matchers.law_patterns:
        for match in pattern.finditer(aligned):
            if any(start <= match.start() < end for start, end in covered):
                continue
            covered.append(match.span())
            _add(found, name, "van_ban", "gazetteer_law")

    for match in LAW_RE.finditer(text):
        if any(start <= match.start() < end for start, end in covered):
            continue  # already named in full by the gazetteer
        words = match.group(2).split()
        if not words[0][0].isupper() or words[0].casefold() in matchers.law_stopwords:
            continue
        if len(words) > 1 and words[1].casefold() in matchers.law_stopwords:
            words = words[:1]
        _add(found, " ".join([match.group(1), *words]), "van_ban", "regex_law")

    for match in DECREE_RE.finditer(text):
        number = re.sub(r"\s+", "", match.group(2))
        _add(found, f"{match.group(1).capitalize()} {number}", "van_ban", "regex_decree")

    return sorted(found.values(), key=lambda item: (item["type"], item["name"]))


def heading_entity(section_path: List[str]) -> Optional[Dict[str, str]]:
    """The title of the chunk's own section, as a corpus-independent topic."""
    if not section_path:
        return None
    leaf = str(section_path[-1]).strip()
    match = HEADING_TITLE_RE.match(leaf) or NUMBERED_HEADING_RE.match(leaf)
    if not match:
        return None
    title = re.sub(r"\s+", " ", match.group(match.lastindex)).strip(" .:;-–")
    if not 2 <= len(title.split()) <= 12:
        return None
    if title[:1].islower():
        return None  # a sentence fragment, e.g. "ệ lần thứ năm ký ngày..."
    if re.search(r"[^\W\d_]\d+$", title) or re.search(r"\.{3,}|…", title):
        return None  # table-of-contents line: "...hệ thống kế toán34"
    if title.isupper():
        title = title.capitalize()
    folded = fold(title)
    matchers = _matchers()
    if any(folded in forms for forms in matchers.canonical_forms.values()):
        return None  # already covered by the canonical entity
    eid = entity_id(title, "tieu_de")
    return {
        "entity_id": eid,
        "name": title,
        "type": "tieu_de",
        "confidence": matchers.confidence["heading"],
        "method": "heading",
    }


def own_article(section_path: List[str], text: str) -> Optional[str]:
    for item in reversed(section_path or []):
        match = ARTICLE_HEADING_RE.match(str(item))
        if match:
            return match.group(1)
    match = ARTICLE_HEADING_RE.match(text or "")
    return match.group(1) if match else None


def link_chunks(chunks: List[Dict[str, Any]]) -> None:
    """Add heading topics, APPLIES_TO targets and same-document REFERENCES."""
    articles: Dict[str, List[str]] = {}
    for chunk in chunks:
        number = own_article(chunk["section_path"], chunk["text"])
        chunk["own_article"] = number
        if number:
            articles.setdefault(number, []).append(chunk["chunk_id"])

    for chunk in chunks:
        topic = heading_entity(chunk["section_path"])
        if topic and all(e["entity_id"] != topic["entity_id"] for e in chunk["entities"]):
            chunk["entities"] = [*chunk["entities"], topic]

        heading = " ".join(str(item) for item in chunk["section_path"][-1:])
        applies = {
            entity["entity_id"]
            for entity in extract_entities(heading)
            if entity["type"] not in local_entity_types()
        }
        if topic:
            applies.add(topic["entity_id"])
        chunk["applies_to"] = sorted(applies)

        references: Dict[str, str] = {}
        for match in ARTICLE_RE.finditer(chunk["text"]):
            number = match.group(1)
            if number == chunk["own_article"]:
                continue
            if EXTERNAL_LAW_RE.search(chunk["text"][match.end():match.end() + 40]):
                continue  # "Điều 5 Luật Doanh nghiệp" is not this document's Điều 5
            for target in articles.get(number, [])[:2]:
                if target != chunk["chunk_id"]:
                    references[target] = f"Điều {number}"
        chunk["references"] = [
            {"target": target, "article": article}
            for target, article in sorted(references.items())
        ]


# Document.source_trust is not set here: UPSERT_DOCUMENT derives it from
# the SourceType node of the knowledge base (00_ontology.cypher).

YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")
LONG_DATE_RE = re.compile(
    r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+((?:19|20)\d{2})",
    re.IGNORECASE,
)


def effective_date(title: str, text: str) -> Tuple[Optional[str], Optional[str]]:
    """(ISO date, where it came from): a year in the title, else the latest
    date in the opening text. Used to order versions and settle conflicts.

    An amendment opens by citing the charter and every earlier amendment in
    order ("Điều lệ ký ngày 23/4/2012, Bản điều chỉnh lần thứ hai ký ngày
    18/02/2013 ... Hôm nay, ngày 22/4/2013"), so the first date is the oldest
    one and the latest date is the document's own.
    """
    match = YEAR_RE.search(title or "")
    if match:
        return f"{match.group(1)}-01-01", "title"
    head = (text or "")[:5000]
    dates = []
    for pattern in (LONG_DATE_RE, DATE_RE):
        for found in pattern.finditer(head):
            day, month, year = (int(group) for group in found.groups())
            if 1 <= month <= 12 and 1 <= day <= 31:
                dates.append(f"{year:04d}-{month:02d}-{day:02d}")
    if dates:
        return max(dates), "text"
    return None, None


def build_record_from_pages(
    title: str,
    source_uri: str,
    source_type: str,
    pages: List[Dict[str, Any]],
    chunker: Optional[AdaptiveChunker] = None,
) -> Dict[str, Any]:
    """Pure builder used by both the PDF and the link ingestion paths."""
    pages = [p for p in pages if (p.get("text") or "").strip()]
    full_text = "\n".join(p.get("text", "") for p in pages)
    content_hash = sha1_text(full_text)
    doc_id = document_id(content_hash, title)
    date, date_source = effective_date(title, full_text)

    chunker = chunker or AdaptiveChunker()
    chunks = chunker.chunk_nodes(pages_to_nodes(pages))

    chunk_records: List[Dict[str, Any]] = []
    all_entities: Dict[str, Dict[str, str]] = {}
    for index, chunk in enumerate(chunks, start=1):
        entities = extract_entities(chunk.content)
        for entity in entities:
            all_entities[entity["entity_id"]] = entity
        chunk_records.append(
            {
                "chunk_id": chunk_id(doc_id, index, chunk.content),
                "chunk_index": index,
                "text": chunk.content,
                "page_start": int(chunk.metadata.get("page_start", 1)),
                "page_end": int(chunk.metadata.get("page_end", 1)),
                "section_path": list(chunk.metadata.get("section_path") or []),
                "content_hash": sha1_text(chunk.content),
                "entities": entities,
            }
        )

    link_chunks(chunk_records)
    for chunk in chunk_records:
        for entity in chunk["entities"]:
            all_entities[entity["entity_id"]] = entity

    return {
        "doc": {
            "doc_id": doc_id,
            "title": title,
            "source_uri": source_uri,
            "source_type": source_type,
            "content_hash": content_hash,
            "page_count": len(pages),
            "char_count": len(full_text),
            "is_current": True,
            "version": 1,
            "effective_date": date,
            "date_source": date_source,
        },
        "chunks": chunk_records,
        "entities": list(all_entities.values()),
    }


def _as_int(value: Any, default: int = 1) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _section_path(value: Any) -> List[str]:
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _chunk_index(chunk: Dict[str, Any], fallback: int) -> int:
    raw = chunk.get("chunk_index")
    if raw is not None:
        return _as_int(raw, fallback)
    match = re.search(r"-c(\d+)$", str(chunk.get("chunk_id") or ""))
    return int(match.group(1)) if match else fallback


def _version_number(metadata: Dict[str, Any], chunk_id_value: str) -> int:
    raw = metadata.get("version_number")
    if raw is not None:
        return _as_int(raw)
    match = re.search(r"-v(\d+)-", chunk_id_value)
    return int(match.group(1)) if match else 1


def build_record_from_ingest_chunks(chunks: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Build graph records from the exact chunks the backend sent to Qdrant.

    The chunk_id is copied verbatim so Neo4j and Qdrant point at the same unit
    of text; this is the bridge that makes graph retrieval citable.
    """
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for chunk in chunks:
        metadata = chunk.get("metadata") or {}
        doc_id = str(metadata.get("document_id") or "").strip()
        if not doc_id:
            continue
        grouped.setdefault(doc_id, []).append(chunk)

    records: List[Dict[str, Any]] = []
    for doc_id, items in grouped.items():
        items = sorted(items, key=lambda item: _chunk_index(item, 0))
        first_meta = items[0].get("metadata") or {}
        title = str(first_meta.get("title") or first_meta.get("document_code") or doc_id)
        max_version = 1
        current_version_id = f"{doc_id}:v1"

        chunk_records: List[Dict[str, Any]] = []
        all_entities: Dict[str, Dict[str, str]] = {}
        seen_chunks = set()
        for position, item in enumerate(items):
            content = str(item.get("content") or "")
            cid = str(item.get("chunk_id") or f"{doc_id}-c{position}")
            if cid in seen_chunks:
                continue
            seen_chunks.add(cid)
            metadata = item.get("metadata") or {}
            item_version = _version_number(metadata, cid)
            item_version_id = str(
                metadata.get("version_id") or f"{doc_id}:v{item_version}"
            )
            if item_version >= max_version:
                max_version = item_version
                current_version_id = item_version_id
            entities = extract_entities(content)
            for entity in entities:
                all_entities[entity["entity_id"]] = entity
            chunk_records.append(
                {
                    "chunk_id": cid,
                    "chunk_index": _chunk_index(item, position),
                    "text": content,
                    "page_start": _as_int(metadata.get("page_start"), 1),
                    "page_end": _as_int(metadata.get("page_end"), 1),
                    "section_path": _section_path(metadata.get("section_path")),
                    "content_hash": sha1_text(content),
                    "version_id": item_version_id,
                    "entities": entities,
                }
            )

        if not chunk_records:
            continue

        link_chunks(chunk_records)
        for chunk in chunk_records:
            for entity in chunk["entities"]:
                all_entities[entity["entity_id"]] = entity

        records.append(
            {
                "doc": {
                    "doc_id": doc_id,
                    "title": title,
                    "source_uri": f"upload:{doc_id}",
                    "source_type": "upload",
                    "content_hash": sha1_text(f"{doc_id}|{current_version_id}"),
                    "page_count": max(chunk["page_end"] for chunk in chunk_records),
                    "char_count": sum(len(chunk["text"]) for chunk in chunk_records),
                    "is_current": True,
                    "version": max_version,
                    "version_id": current_version_id,
                    "document_code": first_meta.get("document_code"),
                    "document_type": first_meta.get("document_type"),
                    "allowed_roles": list(first_meta.get("allowed_roles") or ["*"]),
                    # Governance labels from the backend (ADR 0003).
                    "authority": first_meta.get("authority") or "noi_bo_bat_buoc",
                    "domain": first_meta.get("domain") or "chung",
                    "sensitivity": first_meta.get("sensitivity") or "noi_bo",
                    **_opening_fields(title, first_meta, chunk_records),
                    # What the reviewer confirmed at upload (compare.py): None
                    # clears the choice of an earlier version.
                    "replaces": first_meta.get("replaces"),
                    "replaced_by": first_meta.get("replaced_by"),
                    "amends": first_meta.get("amends"),
                    "standalone": bool(first_meta.get("standalone")),
                },
                "chunks": chunk_records,
                "entities": list(all_entities.values()),
            }
        )
    return records


def _opening_fields(
    title: str, metadata: Dict[str, Any], chunks: List[Dict[str, Any]]
) -> Dict[str, Optional[str]]:
    """The date read from the opening. The backend sends 32 chunks at a time;
    only the batch with the first chunk may set it, or a later batch erases it."""
    if min(chunk["chunk_index"] for chunk in chunks) > 0:
        return {}
    date = effective_date(title, " ".join(chunk["text"] for chunk in chunks[:3]))[0]
    # An edition or amendment without a date of its own counts from its approval.
    return {"effective_date": date or metadata.get("declared_on")}


def source_uri_for(path) -> str:
    """Stable identity of a PDF: POSIX path relative to the working directory.

    Updates find the previous version by source_uri, so "/app/data/x.pdf" and
    "data/x.pdf" must not count as two different sources.
    """
    path_obj = Path(path)
    try:
        return path_obj.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path_obj.as_posix()


def build_pdf_record(path, title: Optional[str] = None) -> Dict[str, Any]:
    """Read a PDF with the existing hybrid parser (text layer + OCR fallback)."""
    path_obj = Path(path)
    pages = extract_text_from_pdf(str(path_obj))
    if not pages:
        raise ValueError(f"Không trích xuất được nội dung: {path_obj}")
    return build_record_from_pages(
        title=title or path_obj.stem.replace("_", " "),
        source_uri=source_uri_for(path_obj),
        source_type="pdf",
        pages=pages,
    )


class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "iframe", "nav", "header", "footer", "aside", "form"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: List[str] = []
        self.parts: List[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in self.SKIP:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self.title_parts.append(data)
        else:
            self.parts.append(data)


def html_to_text(html: str) -> tuple[str, str]:
    parser = _TextExtractor()
    parser.feed(html)
    title = re.sub(r"\s+", " ", "".join(parser.title_parts)).strip()
    text = re.sub(r"\n{3,}", "\n\n", "".join(parser.parts))
    text = re.sub(r"[ \t]{2,}", " ", text).strip()
    return title, text


def fetch_html(url: str, timeout: int = 30) -> str:
    import requests

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }
    response = requests.get(url, headers=headers, allow_redirects=True, timeout=timeout)
    response.raise_for_status()
    return response.text


def build_link_record(url: str, html: Optional[str] = None, title: Optional[str] = None) -> Dict[str, Any]:
    html = html if html is not None else fetch_html(url)
    page_title, text = html_to_text(html)
    if not text:
        raise ValueError(f"Trang không có nội dung văn bản: {url}")
    return build_record_from_pages(
        title=title or page_title or url.rstrip("/").rsplit("/", 1)[-1],
        source_uri=url,
        source_type="web",
        pages=[{"page": 1, "text": text}],
    )
