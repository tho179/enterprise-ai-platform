"""Clean what Tesseract reads from a scan before it is indexed.

A scan holds more than printed words: dot leaders of a table of contents
("Điều 1. Định nghĩa........... 4"), stamps, signatures, handwriting and ruled
lines. Tesseract reads each of them as a run of symbols with a low confidence
("1711711111111111", "EEEEEEEESEEEE", "`<..", "(©\\MASAWV"), which then lands in
the chunks and in the answers. Handwriting cannot be read this way; the honest
result is to leave it out, not to index noise.

It also finds the cells of a table. Tesseract reports one line per table row
with the cells only a wide gap apart; joined with plain spaces, "Tháng 1 2 3"
and "Doanh số 5 7 8" lose which number belongs to which column.

Word boxes are cleaned along with the text, so the highlight of a cited passage
still finds it (see ocr_correction.py).
"""
from __future__ import annotations

import re
from statistics import median
from typing import Dict, List, Sequence, Tuple

# A run of dots, dashes or underscores: the leader between a title and its page.
LEADER_RE = re.compile(r"[.\-–—_·]{4,}")
SAME_CHAR_RUN_RE = re.compile(r"(.)\1{4,}")
KEEP_PUNCTUATION = set("-–—•·.,;:()[]/%+=“”\"'’‘?!")

LOW_CONFIDENCE = 30        # below this a word is dropped unless it is a short number
DOUBTFUL_CONFIDENCE = 60   # below this a word full of symbols is dropped
NO_LETTER_CONFIDENCE = 70  # below this a token without a letter or digit is dropped
ODD_SHARE = 0.3
CELL_GAP = 2.5             # gap between words, in line heights, that starts a new cell
MIN_TABLE_ROWS = 2
LEADER = "......"


def _odd_share(text: str) -> float:
    if not text:
        return 0.0
    odd = sum(1 for char in text if not (char.isalnum() or char in KEEP_PUNCTUATION))
    return odd / len(text)


NUMBER_RE = re.compile(r"\d(?:[\d.,/]{0,8}\d)?%?")


def _is_short_number(text: str) -> bool:
    """"4", "03", "6.837", "10%": figures are read well even at low confidence, and
    a long run of digits ("1711711111111") is noise."""
    return bool(NUMBER_RE.fullmatch(text)) and any(char.isdigit() for char in text) and not SAME_CHAR_RUN_RE.search(text)


SHORT_LEADER_RE = re.compile(r"[.\-–—_·]{3,}")


def strip_leader(text: str, confidence: int = 100) -> Tuple[str, bool]:
    """("LỆ,.....----2---:" -> "LỆ,"), True when a dot leader was cut off. A
    doubtful word ("007...") is cut at three dots, a confident one keeps its ellipsis."""
    match = (SHORT_LEADER_RE if confidence < 50 else LEADER_RE).search(text)
    if not match:
        return text, False
    return text[:match.start()], True


def is_noise(text: str, confidence: int) -> bool:
    """A word that is not text: a stamp, a signature, handwriting, a ruled line."""
    if not text:
        return True
    if _is_short_number(text) and (len(text) <= 2 or confidence >= LOW_CONFIDENCE or re.search(r"[.,/%]", text)):
        return False  # "4", "6.837": a figure; "115112" at confidence 5 is a leader's debris
    letters = sum(1 for char in text if char.isalnum())
    if letters == 0:
        return confidence < NO_LETTER_CONFIDENCE
    if confidence < LOW_CONFIDENCE:
        return True
    if SAME_CHAR_RUN_RE.search(text) and len(text) >= 8:
        return True
    return confidence < DOUBTFUL_CONFIDENCE and _odd_share(text) > ODD_SHARE


def clean_words(words: Sequence[dict]) -> Tuple[List[dict], int]:
    """Words without noise, and how many were dropped. A leader is cut off the
    word it hangs on ("LỆ,......" -> "LỆ,"), flagged `leader` so the line is
    not taken for a table row."""
    kept: List[dict] = []
    dropped = 0
    for word in words:
        text = str(word.get("text", ""))
        confidence = int(word.get("confidence", 100))
        text, leader = strip_leader(text, confidence)
        if leader and not any(char.isalnum() for char in text):
            dropped += 1
            # The line is a title with its page number, not a table row.
            for earlier in reversed(kept):
                if earlier.get("line") == word.get("line"):
                    earlier["leader"] = True
                break
            continue
        # The confidence of "LỆ,........" is that of the leader, not of the word.
        if leader and sum(1 for char in text if char.isalpha()) >= 2:
            confidence = 100
        if is_noise(text, confidence):
            dropped += 1
            continue
        kept.append({**word, "text": text, "leader": leader or word.get("leader", False)})
    return kept, dropped


def _cells(line: Sequence[dict]) -> List[str]:
    """The words of one line, split into cells where the gap is wide."""
    ordered = sorted(line, key=lambda word: word["x"])
    height = median(word["height"] for word in ordered) or 1
    cells: List[List[str]] = [[]]
    end = None
    for word in ordered:
        if end is not None and word["x"] - end > CELL_GAP * height:
            cells.append([])
        cells[-1].append(word["text"])
        end = word["x"] + word["width"]
    return [" ".join(cell) for cell in cells]


def lines_to_text(lines: Sequence[Sequence[dict]]) -> str:
    """Text of the lines of a page. Two or more lines in a row split into the same
    number of cells are table rows: "cell | cell". Anything else is plain text."""
    cells = [_cells(line) if line and not any(word.get("leader") for word in line) else None for line in lines]
    texts: List[str] = []
    index = 0
    while index < len(lines):
        count = len(cells[index]) if cells[index] else 0
        run = index
        if count >= 2:
            while run + 1 < len(lines) and cells[run + 1] and len(cells[run + 1]) == count:
                run += 1
        if count >= 2 and run - index + 1 >= MIN_TABLE_ROWS:
            texts += [" | ".join(cells[i]) for i in range(index, run + 1)]
            index = run + 1
        else:
            line = [word["text"] for word in lines[index]]
            if any(word.get("leader") for word in lines[index]):
                # The leader itself was noise, but a contents page is recognised by it
                # (knowledge_graph/extract.py): leave one, before the page number.
                number = bool(line) and re.fullmatch(r"[0-9IVXLivxl§]{1,4}", line[-1]) is not None
                line.insert(len(line) - 1 if number and len(line) > 1 else len(line), LEADER)
            texts.append(" ".join(line))
            index += 1
    return "\n".join(text for text in texts if text.strip())


def group_lines(words: Sequence[dict], keys: Sequence[Tuple[int, int, int]]) -> List[List[dict]]:
    """Words grouped by Tesseract line (block, paragraph, line), in reading order."""
    grouped: Dict[Tuple[int, int, int], List[dict]] = {}
    for word, key in zip(words, keys):
        grouped.setdefault(key, []).append(word)
    return list(grouped.values())
