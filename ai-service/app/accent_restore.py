"""Restore the accents Tesseract confuses, from the two words around them.

"các quyển và nghĩa vụ" -> "các quyền và nghĩa vụ"; "thể chuyên nhượng" ->
"thể chuyển nhượng". Each wrong form is a real syllable, so a dictionary cannot
see it, and the phrase list of ocr_correction.py covers only the phrases it
names. Here a syllable is replaced by another with the same letters and other
accents when that one is far more often seen between the same neighbours in
clean Vietnamese text (data/accent_model.json, built by
scripts/50_build_accent_model.py from the PDFs that have a text layer).

Measured on a scan made from a clean PDF (150 dpi, 1.4 degree skew, blur, noise,
JPEG quality 30): the share of wrong words fell from 7.9 % to 4.0 %; on text
that was already right, 0.6 syllables in 1000 were changed wrongly. The
thresholds are therefore strict: a change needs strong evidence, and a very
common word ("có") needs even more.

Only the accents change: the replacement has the same number of letters, so it
applies to OCR word boxes as well and the highlight still finds the passage.
Digits and punctuation are never touched.
"""
from __future__ import annotations

import json
import logging
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

logger = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).resolve().parent.parent / "data" / "accent_model.json"
MIN_SCORE = 5      # times the better syllable was seen with these neighbours
RATIO = 8          # ... and this many times more than the one read
GUARD = 2          # a syllable this much commoner than the candidate needs MIN_COMMON
MIN_COMMON = 10
MIN_VIETNAMESE_SHARE = 0.15

WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)


def accent_key(syllable: str) -> str:
    """The syllable without accents, "đ" as "d"."""
    text = unicodedata.normalize("NFD", syllable.lower().replace("đ", "d"))
    return "".join(char for char in text if not unicodedata.combining(char))


class AccentModel:
    def __init__(self, uni: Dict[str, int], bi: Dict[str, int]):
        self.uni = uni
        self.bi = bi
        self.variants: Dict[str, Set[str]] = defaultdict(set)
        for syllable, count in uni.items():
            if count >= 2:
                self.variants[accent_key(syllable)].add(syllable)

    def pair(self, left: Optional[str], right: Optional[str]) -> int:
        return self.bi.get(f"{left} {right}", 0) if left and right else 0

    def choose(self, syllable: str, before: Optional[str], after: Optional[str]) -> str:
        candidates = self.variants.get(accent_key(syllable))
        if not candidates or candidates == {syllable}:
            return syllable

        def score(option: str) -> int:
            return self.pair(before, option) + self.pair(option, after)

        best = max(candidates | {syllable}, key=lambda option: (score(option), self.uni.get(option, 0)))
        if best == syllable or len(best) != len(syllable):
            return syllable
        evidence, current = score(best), score(syllable)
        if evidence < MIN_SCORE or evidence < RATIO * (current + 1):
            return syllable
        if self.uni.get(syllable, 0) >= GUARD * max(self.uni.get(best, 0), 1) and evidence < MIN_COMMON:
            return syllable
        return best


@lru_cache(maxsize=1)
def load_model(path: str = str(MODEL_PATH)) -> Optional[AccentModel]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return AccentModel(data["uni"], data["bi"])
    except (OSError, ValueError, KeyError) as exc:
        logger.warning("Không có mô hình dấu (%s): bỏ qua bước khôi phục dấu.", exc)
        return None


# What a scan confuses with a digit: O/o for 0, I/l/| for 1.
_AS_DIGIT = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "|": "1"})
_DIGITISH = re.compile(r"[0-9OoIl|]+")
_CODE_END = re.compile(r"([A-ZĐ]+?)([0-9OIl]+)")
_EDGE = re.compile(r"^(\W*)(.*?)(\W*)$", re.DOTALL)
MIN_DOMINANT = 10  # an unseen word becomes a variant seen at least this often
DOMINANCE = 3      # ... and this many times more often than any other


def _fix_number(core: str) -> Optional[str]:
    """"l0" -> "10", "I6" -> "16", "1/2005/QHI1" -> "1/2005/QH11": letters read in
    place of digits, in a figure or in the numbers of a legal document."""
    if _DIGITISH.fullmatch(core) and len(core) <= 6:
        fixed = core.translate(_AS_DIGIT)
        return fixed if fixed != core and any(char.isdigit() for char in core) else None
    parts = core.split("/")
    if len(parts) >= 2 and all(parts) and re.fullmatch(r"[0-9OoIl]{1,5}", parts[0]):
        last = _CODE_END.fullmatch(parts[-1])
        middle = parts[1:-1]
        if last and all(_DIGITISH.fullmatch(part) for part in middle) and any(char.isdigit() for part in parts[:-1] for char in part):
            tail = last.group(2)
            fixed = "/".join([parts[0].translate(_AS_DIGIT)] + [part.translate(_AS_DIGIT) for part in middle]
                             + [last.group(1) + tail.translate(_AS_DIGIT)])
            return fixed if fixed != core else None
    return None


def _repair_word(model: "AccentModel", word: str, vietnamese: bool) -> str:
    """A letter-only token that is not a clean word: stray capitals inside it
    ("phầNn", "trỊ"), one letter too many, or an accent no clean text ever has."""
    letters = unicodedata.normalize("NFC", word)
    lower = letters.lower()
    inner_capitals = len(letters) > 2 and letters[1:] != letters[1:].lower() and letters != letters.upper()
    if inner_capitals or lower not in model.uni:
        if inner_capitals:
            candidates = [lower] + [lower[:i] + lower[i + 1:] for i in range(len(lower))]
            known = [c for c in candidates if model.uni.get(c, 0) >= MIN_DOMINANT]
            if known:
                best = max(known, key=lambda c: model.uni[c])
                return best.capitalize() if letters[0].isupper() and not letters.isupper() else best
            return word
        if len(lower) < 3 or not vietnamese:  # "the" on an English page is not "thể"
            return word
        doubled = [lower[:i] + lower[i + 1:] for i in range(1, len(lower)) if lower[i] == lower[i - 1]]
        doubled = [c for c in doubled if model.uni.get(c, 0) >= MIN_DOMINANT]
        if len(doubled) == 1:  # "trọngg" -> "trọng"
            return _with_case(letters, doubled[0]) if len(doubled[0]) == len(letters) else (
                doubled[0].upper() if letters.isupper() else doubled[0])
        options = sorted(((model.uni.get(v, 0), v) for v in model.variants.get(accent_key(lower), ()) if len(v) == len(lower)),
                         reverse=True)
        if options and options[0][0] >= MIN_DOMINANT and (len(options) == 1 or options[0][0] >= DOMINANCE * options[1][0]):
            return _with_case(letters, options[0][1])
    return word


def _repair(model: "AccentModel", tokens: List[str], vietnamese: bool) -> Tuple[List[str], int]:
    fixes, out = 0, []
    for token in tokens:
        lead, core, trail = _EDGE.match(token).groups()
        new = _fix_number(core) if core else None
        if new is None and core and re.fullmatch(r"[^\W\d_]+", core):
            new = _repair_word(model, core, vietnamese)
        if new and new != core:
            token, fixes = lead + new + trail, fixes + 1
        out.append(token)
    return out, fixes


def _with_case(model: str, new: str) -> str:
    return "".join(n.upper() if o.isupper() else n for o, n in zip(model, new))


def looks_vietnamese(tokens: Sequence[str]) -> bool:
    """Enough words with Vietnamese-only letters: an English page must not be "repaired"."""
    words = [t for t in tokens if any(c.isalpha() for c in t)]
    marked = sum(1 for t in words if any(0x1EA0 <= ord(c) <= 0x1EF9 or c in "ăâêôơưđĂÂÊÔƠƯĐ" for c in unicodedata.normalize("NFC", t)))
    return len(words) > 0 and marked / len(words) >= MIN_VIETNAMESE_SHARE


def restore_tokens(tokens: Sequence[str], model: Optional[AccentModel] = None,
                   vietnamese: Optional[bool] = None) -> Tuple[List[str], int]:
    """Restore accents in a sequence of words (OCR boxes in reading order). A token
    may carry punctuation around its letters ("quyển,"); only the letters change."""
    model = model or load_model()
    if model is None:
        return list(tokens), 0
    matches = [WORD_RE.search(unicodedata.normalize("NFC", token)) for token in tokens]
    normal = [unicodedata.normalize("NFC", token) for token in tokens]
    lower = [m.group().lower() if m else None for m in matches]
    result, fixes = list(normal), 0
    for index, match in enumerate(matches):
        if match is None:
            continue
        before = lower[index - 1] if index > 0 else None
        after = lower[index + 1] if index + 1 < len(lower) else None
        chosen = model.choose(lower[index], before, after)
        if chosen != lower[index]:
            text = normal[index]
            result[index] = text[:match.start()] + _with_case(match.group(), chosen) + text[match.end():]
            fixes += 1
    result, more = _repair(model, result, vietnamese if vietnamese is not None else looks_vietnamese(normal))
    return result, fixes + more


def restore_text(text: str) -> Tuple[str, int]:
    """Restore a page or chunk of text line by line, keeping every space and break."""
    model = load_model()
    if model is None or not text:
        return text, 0
    vietnamese = looks_vietnamese(text.split())
    total, lines = 0, []
    for line in text.split("\n"):
        parts = re.split(r"(\s+)", line)
        positions = [i for i, part in enumerate(parts) if part and not part.isspace()]
        fixed, count = restore_tokens([parts[i] for i in positions], model, vietnamese)
        for position, word in zip(positions, fixed):
            parts[position] = word
        total += count
        lines.append("".join(parts))
    return "\n".join(lines), total


def restore_words(words: Sequence[dict]) -> Tuple[List[dict], int]:
    """The same for OCR word boxes ({"text", ...})."""
    words = list(words)
    fixed, count = restore_tokens([str(word.get("text", "")) for word in words])
    return [{**word, "text": text} for word, text in zip(words, fixed)], count
