"""Compare one new document with everything the knowledge base already holds.

Answers the question an uploader cannot: is this file a copy, a new edition of
X, an older one, an amendment of some articles of X, or a document of its own? No LLM is
involved: the text is measured (shingle overlap, titles, years, "thay thế …",
"Sửa đổi Điều …"), so a confidential file never leaves the machine and the same
file always gets the same answer.

Overlap alone cannot decide. In the real corpus the editions of the charter
share 83-91 % of their text, and two *different* amendments share 85 %. Between
the two thresholds of rule DUP_trung_lap (similar, duplicate) a second sign is
needed; without one the verdict is UNSURE and a person decides.

The verdict is a suggestion. It takes effect when an administrator approves the
version: the choice travels with the chunks (`replaces`,
`replaced_by`, `amends`, `standalone`) and 09_inference.cypher applies it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from . import amendments
from .consistency import overlap, shingles
from .extract import effective_date
from .ids import fold

DUPLICATE = "DUPLICATE"
NEW_VERSION = "NEW_VERSION"
OLD_VERSION = "OLD_VERSION"    # an older edition than the one in force
AMENDS = "AMENDS"
UNSURE = "UNSURE"
NEW = "NEW"

MIN_SHINGLES = 30          # shorter texts share boilerplate with anything
EXTENDS = 0.9              # the old text is at most this part of the new one: text was added
RELATED = 0.3              # worth naming as "closest document"
MAX_CANDIDATES = 5
MAX_SECTIONS = 60          # per list; the counts are always complete
MAX_EXCERPTS = 3
MIN_SENTENCE_WORDS = 6
EXCERPT_CHARS = 280
EDGE_CHARS = 6000          # where a text says what it replaces: opening, final provisions

# "thay thế bởi/bằng X" says the opposite: X replaces the text in hand. The tail is
# a lookahead, so a second "thay thế" inside it is still found.
REPLACES_RE = re.compile(r"\bthay the\b(?! (?:boi|bang)\b)(?: cho)?(?=(?P<tail>.{0,220}))")
# "không thay thế", "không có giá trị thay thế"; not "không còn hiệu lực và thay thế".
NOT_BEFORE_RE = re.compile(r"\b(?:khong|chua)(?: (?!(?:va|ma|con)\b)\w+){0,4} $")
# Where the replaced name can no longer follow: the sentence ends ("1. " is the
# number of a list item, "TP. " an abbreviation), or the text goes on to what it is based on.
TAIL_END_RE = re.compile(r"(?<!\b\d)(?<!\b\d\d)(?<!\btp)\.(?= |$)|(?<!\bkem) theo\b|\bcan cu\b")
ARTICLE_HEADING_RE = re.compile(r"^\s*dieu\s+(\d+[a-z]?|[li])\b[\s.:\-]*(.*)$")
# Section names that say nothing about the content.
PLAIN_SECTION_RE = re.compile(r"^(?:trang \d+|phan mo dau)$")
WORD_RE = re.compile(r"[a-z0-9]+")
UNIT_SPLIT_RE = re.compile(r"(?<=[.;:!?])\s+|\n+")


@dataclass
class Document:
    doc_id: str
    title: str
    chunks: List[Dict[str, Any]]                 # [{text, section_path}] in order
    source_type: str = "upload"                  # upload | pdf | web | pending
    is_current: bool = True
    duplicate_of: Optional[str] = None
    superseded_by: Optional[str] = None
    date: Optional[str] = None
    allowed_roles: List[str] = field(default_factory=lambda: ["*"])

    def __post_init__(self) -> None:
        self.text = "\n".join(chunk.get("text") or "" for chunk in self.chunks)
        self.grams: Set[int] = shingles(self.text)
        self.series = amendments.series_key(self.title)


@dataclass
class Measured:
    document: Document
    score: float
    ratio: float               # length of the shorter text / the longer one


def _percent(score: float) -> str:
    return f"{int(score * 100)}%"


def _year(document: Document) -> Optional[int]:
    found = amendments.YEAR_RE.search(document.title)
    return int(found.group(0)) if found else None


def _measure(new: Document, other: Document) -> Measured:
    small, large = sorted((len(new.grams), len(other.grams)))
    if small < MIN_SHINGLES and new.grams != other.grams:
        return Measured(other, 0.0, 0.0)
    return Measured(other, overlap(new.grams, other.grams), small / large if large else 0.0)


def _in_force(document: Document, by_id: Dict[str, Document]) -> Document:
    """The copy that is kept, then the newest edition."""
    seen = {document.doc_id}
    while True:
        following = by_id.get(document.duplicate_of or document.superseded_by or "")
        if following is None or following.doc_id in seen:
            return document
        seen.add(following.doc_id)
        document = following


def _replaced_names(text: str) -> List[str]:
    """What each "thay thế" in the opening and the final provisions is said of."""
    edges = [text] if len(text) <= 2 * EDGE_CHARS else [text[:EDGE_CHARS], text[-EDGE_CHARS:]]
    names = []
    for edge in map(fold, edges):
        for match in REPLACES_RE.finditer(edge):
            if not NOT_BEFORE_RE.search(edge[max(0, match.start() - 80):match.start()]):
                names.append(" ".join(WORD_RE.findall(TAIL_END_RE.split(match.group("tail"), maxsplit=1)[0])))
    return names


def _names(tails: Sequence[str], other: Document) -> bool:
    return len(other.series.split()) >= amendments.MIN_KEY_WORDS and any(
        re.search(rf"\b{re.escape(other.series)}\b", tail) for tail in tails)


# ------------------------------------------------------------------- changes
@dataclass
class Section:
    label: str
    number: Optional[str]
    name: Set[str]
    text: str = ""


def _sections(document: Document) -> List[Section]:
    """The articles (or headings) of a document; [] when it has none."""
    sections: List[Section] = []
    for chunk in document.chunks:
        path = [part for part in chunk.get("section_path") or [] if part and part.strip()]
        article = next((part for part in reversed(path) if ARTICLE_HEADING_RE.match(fold(part))), None)
        label = article or (path[-1] if path else "")
        if not label or PLAIN_SECTION_RE.match(fold(label)):
            continue
        # A long article spans several chunks in a row, and a scan may read its
        # heading differently in each; the same heading further on ("Điều 1" of
        # an annex) is another section.
        match = ARTICLE_HEADING_RE.match(fold(label))
        number = match.group(1) if match else None
        previous = sections[-1] if sections else None
        if previous is None or (previous.label != label and (number is None or number != previous.number)):
            sections.append(Section(
                label=label,
                number=number,
                name=set(WORD_RE.findall(match.group(2) if match else fold(label))),
            ))
        sections[-1].text += "\n" + (chunk.get("text") or "")
    return sections


def _trigrams(text: str) -> Set[Tuple[str, ...]]:
    words = WORD_RE.findall(fold(text))
    if len(words) < 3:
        return {tuple(words)} if words else set()
    return {tuple(words[i:i + 3]) for i in range(len(words) - 2)}


def _words(text: str) -> str:
    return " ".join(WORD_RE.findall(fold(text)))


def _missing_units(text: str, other: Set[Tuple[str, ...]]) -> List[str]:
    """Sentences of `text` that `other` does not say. One changed number is a
    change, however much of the sentence stays the same."""
    missing = []
    for unit in UNIT_SPLIT_RE.split(text):
        unit = " ".join(unit.split())
        grams = _trigrams(unit)
        if len(grams) < 3:
            continue
        shared = len(grams & other) / len(grams)
        numbers = {gram for gram in grams if any(char.isdigit() for word in gram for char in word)}
        if shared < 0.7 or (shared < 1.0 and numbers and len(numbers & other) < len(numbers)):
            missing.append(unit)
    return missing


def _sentences(text: str) -> Iterable[Tuple[Tuple[str, ...], Tuple[str, ...], str]]:
    """(words without numbers, numbers, sentence) of every sentence long enough to mean something."""
    for unit in UNIT_SPLIT_RE.split(text):
        words = WORD_RE.findall(fold(unit))
        # "1." before or after a sentence is the number of a clause, not a figure.
        while words and words[0].isdigit():
            words.pop(0)
        while words and words[-1].isdigit():
            words.pop()
        plain = tuple(word for word in words if not word.isdigit())
        if len(plain) >= MIN_SENTENCE_WORDS:
            yield plain, tuple(word for word in words if word.isdigit()), " ".join(unit.split())


def changed_figures(new: Document, old: Document) -> List[str]:
    """Sentences of the new text that say the same words with other numbers
    ("12 ngày" -> "15 ngày"). Reading a scan twice does not produce these."""
    known: Dict[Tuple[str, ...], Set[Tuple[str, ...]]] = {}
    for plain, numbers, _ in _sentences(old.text):
        known.setdefault(plain, set()).add(numbers)
    return [unit for plain, numbers, unit in _sentences(new.text)
            if numbers and numbers not in known.get(plain, {numbers})
            and any(len(other) == len(numbers) for other in known[plain])]


def _pair_sections(new: List[Section], old: List[Section]) -> List[Tuple[Optional[Section], Optional[Section]]]:
    """Same heading, else same number and related text, else same text: an
    inserted article renumbers every article after it."""
    grams = {id(section): _trigrams(section.text) for section in new + old}

    def alike(a: Section, b: Section) -> float:
        return overlap(grams[id(a)], grams[id(b)])  # type: ignore[arg-type]

    def named_alike(a: Section, b: Section) -> bool:
        union = a.name | b.name
        return bool(union) and len(a.name & b.name) / len(union) >= 0.7

    free = list(old)
    partner: Dict[int, Section] = {}
    for rule in (
        lambda a, b: named_alike(a, b) and a.number == b.number,
        named_alike,
        lambda a, b: a.number is not None and a.number == b.number and alike(a, b) >= 0.3,
        lambda a, b: alike(a, b) >= 0.6,
    ):
        for section in new:
            if id(section) in partner:
                continue
            fitting = [candidate for candidate in free if rule(section, candidate)]
            if fitting:
                best = max(fitting, key=lambda candidate: alike(section, candidate))
                partner[id(section)] = best
                free.remove(best)
    pairs: List[Tuple[Optional[Section], Optional[Section]]] = [
        (section, partner.get(id(section))) for section in new
    ]
    return pairs + [(None, section) for section in free]


def _excerpts(units: List[str]) -> List[str]:
    return [unit if len(unit) <= EXCERPT_CHARS else unit[:EXCERPT_CHARS].rstrip() + "…"
            for unit in units[:MAX_EXCERPTS]]


def changes(new: Document, old: Document) -> Dict[str, Any]:
    """What the new text adds, changes and drops, article by article."""
    new_sections, old_sections = _sections(new), _sections(old)
    result: Dict[str, Any] = {
        "targetId": old.doc_id, "targetTitle": old.title, "byArticle": bool(new_sections and old_sections),
        "added": [], "changed": [], "removed": [],
        "addedCount": 0, "changedCount": 0, "removedCount": 0, "unchangedCount": 0,
    }
    if not result["byArticle"]:
        new_sections = [Section("Toàn văn", None, {"toan", "van"}, new.text)]
        old_sections = [Section("Toàn văn", None, {"toan", "van"}, old.text)]
    new_all, old_all = _trigrams(new.text), _trigrams(old.text)
    new_words, old_words = _words(new.text), _words(old.text)

    def unless_moved(units: List[str], whole: str) -> List[str]:
        return [unit for unit in units if f" {_words(unit)} " not in f" {whole} "]

    for section, before in _pair_sections(new_sections, old_sections):
        if section is None:
            kind, item = "removed", {"section": before.label,
                                     "before": _excerpts(_missing_units(before.text, new_all))}
            if not item["before"]:
                continue  # its text moved into another article
        elif before is None:
            kind, item = "added", {"section": section.label,
                                   "after": _excerpts(_missing_units(section.text, old_all))}
            if not item["after"]:
                continue
        else:
            after = unless_moved(_missing_units(section.text, _trigrams(before.text)), old_words)
            gone = unless_moved(_missing_units(before.text, _trigrams(section.text)), new_words)
            if not after and not gone:
                result["unchangedCount"] += 1
                continue
            kind, item = "changed", {"section": section.label, "previousSection": before.label,
                                     "before": _excerpts(gone), "after": _excerpts(after)}
        result[f"{kind}Count"] += 1
        if len(result[kind]) < MAX_SECTIONS:
            result[kind].append(item)
    return result


CLAUSE_MARK_RE = re.compile(r"(?<![\w%.,)/-])(\d{1,2})\.(?=\s)")


def _clause_text(article_text: str, number: str) -> Optional[str]:
    """The text of clause `number` ("3. …") inside an article, or None.
    Clauses are found in order, so "10%" or "Điều 26." never count as one."""
    marks: List[Tuple[int, int]] = []
    expected = 1
    for match in CLAUSE_MARK_RE.finditer(article_text):
        if int(match.group(1)) == expected:
            marks.append((expected, match.start()))
            expected += 1
    for index, (clause, start) in enumerate(marks):
        if str(clause) == str(int(number)):
            end = marks[index + 1][1] if index + 1 < len(marks) else len(article_text)
            return " ".join(article_text[start:end].split())
    return None


def amendment_changes(new: Document, old: Document) -> Optional[Dict[str, Any]]:
    """What an amendment changes in `old`, directive by directive; None when it
    names no article of it. The articles it does not mention are untouched, not
    dropped: an amendment restates only what it changes."""
    directives = [item for chunk in new.chunks for item in amendments.directive_bodies(chunk.get("text") or "")]
    old_sections = _sections(old)
    by_number = {}
    for section in old_sections:
        if section.number:
            by_number.setdefault(section.number, section)
    result: Dict[str, Any] = {
        "targetId": old.doc_id, "targetTitle": old.title, "byArticle": True, "amendment": True,
        "added": [], "changed": [], "removed": [],
        "addedCount": 0, "changedCount": 0, "removedCount": 0, "unchangedCount": 0,
    }
    touched: Set[str] = set()
    for directive in directives:
        article, clauses, action = directive["article"], directive["clauses"], directive["action"]
        section = by_number.get(article)
        label = section.label.split(">")[-1].strip() if section else f"Điều {article}"
        if clauses:
            label += ", khoản " + ", ".join(clauses)
        if section:
            touched.add(article)
            texts = [_clause_text(section.text, clause) for clause in clauses] if clauses else [" ".join(section.text.split())]
            before_text = " ".join(text for text in texts if text) or " ".join(section.text.split())
        else:
            before_text = ""
        after_text = directive["body"]
        if action == "bai_bo":
            kind, item = "removed", {"section": label, "before": _excerpts(_missing_units(before_text, set()) or [before_text])}
        elif action == "bo_sung" and not (before_text and not clauses):
            kind, item = "added", {"section": label, "after": _excerpts(_missing_units(after_text, set()) or [after_text])}
        else:
            before_grams, after_grams = _trigrams(before_text), _trigrams(after_text)
            gone = _missing_units(before_text, after_grams)
            added = _missing_units(after_text, before_grams)
            if before_text and not gone and not added:
                result["unchangedCount"] += 1
                continue
            kind, item = "changed", {"section": label, "before": _excerpts(gone) or ([] if before_text else ["(không tìm thấy trong bản gốc)"]),
                                     "after": _excerpts(added) or _excerpts([after_text])}
        result[f"{kind}Count"] += 1
        if len(result[kind]) < MAX_SECTIONS:
            result[kind].append(item)
    if not directives or not touched and not result["addedCount"]:
        return None
    result["unchangedCount"] += len([n for n in by_number if n not in touched])
    return result



# ------------------------------------------------------------------- verdict
def _amended(new: Document, others: Sequence[Document]) -> Tuple[List[str], List[Dict[str, Any]]]:
    """(ids of the named base documents, directives) when the text amends one."""
    titles = [{"doc_id": other.doc_id, "title": other.title, "chunks": []} for other in others]
    measured = amendments.measure([{
        "doc_id": new.doc_id, "title": new.title,
        "chunks": [{"chunk_id": str(index), "text": chunk.get("text")} for index, chunk in enumerate(new.chunks)],
    }, *titles])
    bases = [base for mention in measured["mentions"] for base in mention["bases"]]
    return bases, measured["directives"]


def _roles_lost(new: Document, old: Document) -> List[str]:
    if "*" in new.allowed_roles:
        return []
    if "*" in old.allowed_roles:
        return ["*"]
    return sorted(set(old.allowed_roles) - set(new.allowed_roles))


def compare(
    new: Document,
    others: Iterable[Document],
    duplicate: float,
    similar: float,
    min_ratio: float,
    previous_id: Optional[str] = None,
    target_id: Optional[str] = None,
) -> Dict[str, Any]:
    """The verdict, its reasons and the closest documents.

    previous_id: the document this is the next version of (its own record in the
    KB), compared apart because being alike is expected there.
    target_id: show the changes against this document instead of the suggested one.
    """
    everything = list(others)
    by_id = {document.doc_id: document for document in everything}
    previous = by_id.get(previous_id or "")
    others = [document for document in everything if document.doc_id not in (new.doc_id, previous_id)]
    if new.date is None:
        new.date = effective_date(new.title, new.text)[0]
    new_year = _year(new)
    replaced = _replaced_names(new.text)

    measured = sorted((_measure(new, other) for other in others),
                      key=lambda item: (item.score, item.document.is_current, item.ratio), reverse=True)
    # A document and its copies have one figure, the highest: every sentence shown
    # to a person about this document says the same percentage.
    scores: Dict[str, float] = {}
    for item in measured:
        for doc_id in (item.document.doc_id, item.document.duplicate_of):
            if doc_id:
                scores[doc_id] = max(scores.get(doc_id, 0.0), item.score)

    def score_of(document: Document) -> float:
        return scores[document.doc_id] if document.doc_id in scores else _measure(new, document).score

    def restates_only(base: Document) -> bool:
        """The text names `base` and amends it, without restating it."""
        bases, _ = _amended(new, [base])
        if base.doc_id not in bases:
            return False
        against = _measure(new, base)
        return against.score < similar or against.ratio < min_ratio

    def result(verdict: str, target: Optional[Document], reasons: List[str],
               articles: Optional[List[Dict[str, Any]]] = None,
               differences: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        warnings = []
        if target is not None and verdict == NEW_VERSION and _roles_lost(new, target):
            warnings.append("Có người đọc được bản cũ nhưng không đọc được bản mới. Kiểm tra lại vai trò được xem.")
        # A document and its copies are one line; the kept copy stands for them.
        listed: Dict[str, Dict[str, Any]] = {}
        for item in measured:
            kept = by_id.get(item.document.duplicate_of or "") or item.document
            if kept.doc_id in (new.doc_id, previous_id) or kept.doc_id in listed:
                continue
            wanted = target is not None and kept.doc_id == target.doc_id
            if (item.score < RELATED or len(listed) >= MAX_CANDIDATES) and not wanted:
                continue
            in_force = _in_force(kept, by_id)
            listed[kept.doc_id] = {
                "documentId": kept.doc_id, "title": kept.title, "sourceType": kept.source_type,
                "overlap": round(score_of(kept), 4), "inForce": kept.is_current,
                "replacedBy": None if in_force is kept else in_force.title,
                "replacedByRoles": None if in_force is kept else in_force.allowed_roles,
                "allowedRoles": kept.allowed_roles,
            }
        chosen = by_id.get(target_id or "")
        shown = chosen or (target if verdict in (NEW_VERSION, OLD_VERSION, UNSURE, AMENDS) else None) or (None if differences else previous)
        if shown is not None:
            differences = (amendment_changes(new, shown) if restates_only(shown) else None) or changes(new, shown)
        return {
            "verdict": verdict,
            "targetId": target.doc_id if target else None,
            "targetTitle": target.title if target else None,
            "reasons": reasons,
            # Who may read the documents the reasons name; the caller hides the
            # reasons from anyone who may not.
            "reasonRoles": [document.allowed_roles for document in everything
                            if any(f"“{document.title}”" in reason for reason in reasons)],
            "warnings": warnings,
            "candidates": list(listed.values()),
            "amendedArticles": articles or [],
            "changes": differences,
            "comparedWith": len({document.duplicate_of or document.doc_id for document in others}),
        }

    # 1. The same text again. A copy named after a later year, or that says it
    # replaces the other one, is an edition with few changes; a longer text that
    # contains the old one has additions. Steps 3 and 4 settle both.
    def extends(item: Measured) -> bool:
        return item.ratio < EXTENDS and len(new.grams) > len(item.document.grams)

    copies = [item for item in measured
              if item.score >= duplicate and item.ratio >= min_ratio and not extends(item)]
    if copies:
        best = copies[0]
        kept = by_id.get(best.document.duplicate_of or "") or best.document
        differences = changes(new, best.document)
        differing = sum(differences[f"{kind}Count"] for kind in ("added", "changed", "removed"))
        kept_year = _year(kept)
        edition = kept.source_type != "pending" and differing and (
            (new_year and kept_year and new_year > kept_year) or _names(replaced, kept))
        figures = changed_figures(new, best.document) if differing and not edition else []
        if figures and kept.source_type != "pending":
            # Nearly the same words with other numbers: a person has to look.
            head = _in_force(kept, by_id)
            return result(UNSURE, head, [
                f"Nội dung giống {_percent(best.score)} với “{kept.title}” nhưng có {len(figures)} câu đổi số liệu.",
                f"Ví dụ: “{_excerpts(figures)[0]}”",
                "Nếu đó là quy định mới, hãy chọn “Bản mới”; nếu chỉ là lỗi quét chữ, hãy chọn “Trùng”."])
        if not edition:
            reasons = [f"Nội dung giống {_percent(best.score)} với “{kept.title}”."]
            if not kept.is_current:
                reasons.append(f"Bản đó đã được thay bằng “{_in_force(kept, by_id).title}”.")
            if kept.source_type == "pending":
                reasons.append("Bản đó cũng đang chờ duyệt.")
            if kept.source_type not in ("upload", "pending"):
                reasons.append("Bản trong kho được nạp sẵn, không mở được tệp gốc. "
                               "Muốn dùng tệp này thay cho bản đó, hãy chọn “Bản mới”.")
            if differing:
                reasons.append(f"Vẫn có {differing} mục khác nhau. Nếu đó là nội dung mới, hãy chọn “Bản mới”.")
            return result(DUPLICATE, kept, reasons, differences=differences if differing else None)

    # A pending document can be the same file twice, never something to replace.
    settled = [item for item in measured if item.document.source_type != "pending"]

    # 2. An amendment restates only the articles it changes.
    bases, directives = _amended(new, [item.document for item in settled])
    if bases:
        heads = [_in_force(by_id[base], by_id) for base in bases]
        head = max(heads, key=lambda document: (document.is_current, document.date or ""))
        against_head = _measure(new, head)
        if against_head.score < similar or against_head.ratio < min_ratio:
            articles = [{"article": item["article"], "clauses": item["clauses"], "action": item["action"]}
                        for item in directives]
            reasons = [f"Phần mở đầu nêu tên “{head.title}” và có {len(articles)} chỉ thị sửa đổi, bổ sung hoặc bãi bỏ Điều."]
            if new.date and head.date and new.date < head.date:
                reasons.append(f"Văn bản này cũ hơn “{head.title}”, nên nội dung sửa đổi có thể đã nằm trong bản đó.")
            return result(AMENDS, head, reasons, articles)

    # 3. An edition of the same text: same name, or it says what it replaces.
    # (an edition in force is newer, the signs agree, overlap, …): the first wins.
    editions: List[Tuple[bool, bool, float, Document, List[str], str]] = []
    for item in settled:
        other, head = item.document, _in_force(item.document, by_id)
        named = _names(replaced, other)
        if not named and (other.series != new.series or len(new.series.split()) < 2):
            continue
        head_year = _year(head)
        alike = f"Nội dung giống {_percent(score_of(head))}."
        if new_year and head_year and new_year < head_year:
            editions.append((True, True, item.score, head, [
                f"Cùng tên nhưng cũ hơn “{head.title}” ({new_year} so với {head_year}).", alike], OLD_VERSION))
        elif named:
            editions.append((False, True, item.score, head, [
                f"Văn bản ghi rõ thay thế “{other.title}”.", alike], NEW_VERSION))
        elif new_year and head_year and new_year > head_year:
            editions.append((False, True, item.score, head, [
                f"Cùng tên với “{head.title}”, năm mới hơn ({new_year} so với {head_year}).", alike], NEW_VERSION))
        elif item.score >= 0.5:
            editions.append((False, True, item.score, head, [
                f"Cùng tên với “{head.title}”, nội dung có thay đổi.",
                "Nội dung bản cũ còn gần như nguyên vẹn, văn bản này có thêm phần mới." if extends(item) else alike,
            ], NEW_VERSION))
        else:
            editions.append((False, False, item.score, head, [
                f"Cùng tên với “{head.title}” nhưng nội dung khác nhiều.", alike], UNSURE))
    if editions:
        *_, head, reasons, verdict = max(editions, key=lambda edition: edition[:3])
        return result(verdict, head, reasons)

    # 4. Much alike, and nothing that says why.
    close = [item for item in settled if item.score >= similar]
    if close:
        best = close[0]
        head = _in_force(best.document, by_id)
        if best.ratio < min_ratio or extends(best):
            longer = len(new.grams) > len(best.document.grams)
            reason = (f"Gần như toàn bộ “{best.document.title}” nằm trong văn bản này."
                      if longer else f"Phần lớn văn bản này đã nằm trong “{best.document.title}”.")
        else:
            reason = f"Nội dung giống {_percent(best.score)} với “{best.document.title}” nhưng tên khác."
        reasons = [reason, "Chưa đủ dấu hiệu để kết luận là bản mới hay tài liệu riêng."]
        kept = by_id.get(best.document.duplicate_of or "") or best.document
        if head is not kept:
            reasons.insert(1, f"“{best.document.title}” đã được thay bằng “{head.title}”; có thể đây là một bản cũ.")
        return result(UNSURE, head, reasons)

    # 5. Its own document.
    reasons = ["Không có tài liệu nào gần giống."]
    if settled and settled[0].score >= RELATED:
        reasons = [f"Gần nhất là “{settled[0].document.title}”, chỉ giống {_percent(settled[0].score)}."]
    if previous is not None:
        same = _measure(new, previous)
        reasons = [f"Giống {_percent(same.score)} với phiên bản đang dùng của chính tài liệu này."]
    return result(NEW, None, reasons)
