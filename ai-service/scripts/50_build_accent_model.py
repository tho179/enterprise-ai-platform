"""Build data/accent_model.json for app/accent_restore.py from PDFs with a text layer.

    python scripts/50_build_accent_model.py DIR [DIR ...]            # write the model
    python scripts/50_build_accent_model.py DIR --holdout PREFIX     # leave out the file(s) starting with PREFIX

Only PDFs whose pages mostly have a text layer and whose text is Vietnamese are
read (a scan would teach the model its own mistakes). The model holds counts of
syllables and of pairs of syllables, never sentences.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
MIN_SYLLABLE = 2
MIN_VIETNAMESE = 0.02  # share of letters that only Vietnamese has


def syllables(line: str) -> list[str]:
    return WORD_RE.findall(unicodedata.normalize("NFC", line).lower())


def read(path: Path) -> str | None:
    with pymupdf.open(path) as document:
        pages = [page.get_text() for page in document]
    if sum(1 for page in pages if len(page.strip()) >= 200) < 0.8 * len(pages):
        return None  # a scan
    text = unicodedata.normalize("NFC", "\n".join(pages))
    vietnamese = sum(1 for char in text if 0x1EA0 <= ord(char) <= 0x1EF9)
    return text if vietnamese / max(len(text), 1) >= MIN_VIETNAMESE else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--holdout", default=None)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "accent_model.json")
    args = parser.parse_args()
    uni: Counter = Counter()
    bi: Counter = Counter()
    used = []
    for folder in args.folders:
        for path in sorted(folder.glob("*.pdf")):
            if args.holdout and path.name.startswith(args.holdout):
                continue
            text = read(path)
            if text is None:
                continue
            used.append(path.name)
            for line in text.split("\n"):
                words = syllables(line)
                uni.update(words)
                bi.update(f"{a} {b}" for a, b in zip(words, words[1:]))
    model = {
        "uni": {word: count for word, count in uni.items() if count >= MIN_SYLLABLE},
        "bi": dict(bi),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(model, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(used)} PDF, {len(model['uni'])} âm tiết, {len(model['bi'])} cặp -> {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
