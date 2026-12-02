"""Phrase-level correction of Vietnamese OCR diacritic errors.

Tesseract (vie) often drops or swaps a stacked accent: "cổ đông" -> "cô đông",
"quyền" -> "quyên", "tổng" -> "tông". Measured on the KB (2026-11-28) the wrong
form of "cổ đông" was more frequent than the right one. Single words cannot be
fixed alone ("cô", "quyên" are real words), so each rule is a phrase whose wrong
form does not occur in corporate text, and only the accent changes.

Every replacement keeps the number of syllables and the length of each one, so
it can be applied to OCR word boxes as well as page text and the highlight still
finds the passage. Capitalisation is copied letter by letter ("Cô Đông" -> "Cổ Đồng").
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, Iterable, List, Sequence, Tuple

# wrong -> right. Counted on the KB before adding: each wrong form appears there
# only as an OCR error (scripts/29_fix_ocr_text.py --dry-run reprints the table).
PHRASES: Tuple[Tuple[str, str], ...] = (
    ("cô đông", "cổ đông"),
    ("cô đồng", "cổ đông"),
    ("cô phần", "cổ phần"),
    ("cô phiếu", "cổ phiếu"),
    ("cô tức", "cổ tức"),
    ("tông giám đốc", "tổng giám đốc"),
    ("tông số", "tổng số"),
    ("giám đôc", "giám đốc"),
    ("quyên và nghĩa vụ", "quyền và nghĩa vụ"),
    ("có quyên", "có quyền"),
    ("các quyên", "các quyền"),
    ("quyên hạn", "quyền hạn"),
    ("quyên lợi", "quyền lợi"),
    ("quyên biểu quyết", "quyền biểu quyết"),
    ("thâm quyên", "thẩm quyền"),
    ("ủy quyên", "ủy quyền"),
    ("uỷ quyên", "uỷ quyền"),
    ("điêu lệ", "điều lệ"),
    ("điêu khoản", "điều khoản"),
    ("điêu hành", "điều hành"),
    ("vôn điều lệ", "vốn điều lệ"),
    ("vốn điêu lệ", "vốn điều lệ"),
    ("hội đông", "hội đồng"),
    ("hợp đông", "hợp đồng"),
    ("kiêm soát", "kiểm soát"),
    ("kiêm toán", "kiểm toán"),
    ("biêu quyết", "biểu quyết"),
    ("bô nhiệm", "bổ nhiệm"),
    ("phiêu bầu", "phiếu bầu"),
    ("chu tịch", "chủ tịch"),
    ("tô chức", "tổ chức"),
    ("phô thông", "phổ thông"),
    ("xứ lý", "xử lý"),
)
# "có quyên góp" (to donate) is real Vietnamese: a rule ending in one of these
# words is skipped when the next word is the one listed.
NOT_BEFORE: Dict[str, Tuple[str, ...]] = {"quyên": ("góp",)}
# "Điêu 12" -> "Điều 12": an article number makes the word unambiguous.
_ARTICLE = ("điêu", "điều")
_ARTICLE_NUMBER = re.compile(r"^(?:\d{1,3}|[ivxlc]{1,6})[.:]?$", re.IGNORECASE)

_EDGE = re.compile(r"^(\W*)(.*?)(\W*)$", re.DOTALL)


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _rules() -> List[Tuple[Tuple[str, ...], Tuple[str, ...]]]:
    rules = []
    for wrong, right in PHRASES:
        source, target = tuple(_nfc(wrong).split()), tuple(_nfc(right).split())
        assert len(source) == len(target), (wrong, right)
        assert all(len(a) == len(b) for a, b in zip(source, target)), (wrong, right)
        rules.append((source, target))
    # Longest first, so "vôn điều lệ" wins over a shorter rule at the same place.
    return sorted(rules, key=lambda rule: -len(rule[0]))


RULES = _rules()


def _split(token: str) -> Tuple[str, str, str]:
    lead, core, trail = _EDGE.match(token).groups()
    return lead, core, trail


def _with_case(model: str, word: str) -> str:
    return "".join(
        new.upper() if old.isupper() else new for old, new in zip(model, word)
    )


def correct_tokens(tokens: Sequence[str]) -> Tuple[List[str], int]:
    """Correct a sequence of words (page text split on spaces, or OCR boxes).

    Repeated until nothing changes: "Tông giám đôc" needs "đốc" fixed before
    "tổng giám đốc" can match."""
    result, total = [_nfc(token) for token in tokens], 0
    for _ in range(3):
        result, fixes = _correct_once(result)
        total += fixes
        if not fixes:
            break
    return result, total


def _correct_once(result: List[str]) -> Tuple[List[str], int]:
    result = list(result)
    cores = [_split(token)[1].lower() for token in result]
    fixes = 0
    index = 0
    while index < len(result):
        matched = 0
        for source, target in RULES:
            size = len(source)
            if tuple(cores[index:index + size]) != source:
                continue
            # Punctuation inside the phrase ("cô, đông") means two phrases.
            if any(_split(result[i])[2] for i in range(index, index + size - 1)):
                continue
            following = cores[index + size] if index + size < len(cores) else ""
            if following in NOT_BEFORE.get(source[-1], ()):
                continue
            for offset, word in enumerate(target):
                lead, core, trail = _split(result[index + offset])
                if core.lower() != word:
                    result[index + offset] = lead + _with_case(core, word) + trail
                    cores[index + offset] = word
                    fixes += 1
            matched = size
            break
        if not matched and cores[index] == _ARTICLE[0] and index + 1 < len(cores):
            if _ARTICLE_NUMBER.match(_split(result[index + 1])[1]):
                lead, core, trail = _split(result[index])
                result[index] = lead + _with_case(core, _ARTICLE[1]) + trail
                cores[index] = _ARTICLE[1]
                fixes += 1
        index += matched or 1
    return result, fixes


_SPACE = re.compile(r"(\s+)")


def correct_text(text: str) -> Tuple[str, int]:
    """Correct page or chunk text, keeping every space and line break."""
    parts = _SPACE.split(_nfc(text or ""))
    positions = [i for i, part in enumerate(parts) if part and not part.isspace()]
    corrected, fixes = correct_tokens([parts[i] for i in positions])
    for position, word in zip(positions, corrected):
        parts[position] = word
    return "".join(parts), fixes


def correct_words(words: Iterable[dict]) -> Tuple[List[dict], int]:
    """Correct OCR word boxes ({"text", ...}) in reading order."""
    words = list(words)
    corrected, fixes = correct_tokens([str(word.get("text", "")) for word in words])
    return [{**word, "text": text} for word, text in zip(words, corrected)], fixes
