"""Renumber figures and tables of rut_gon/chuong_1..6.md and phu_luc.md (Hình A.1, ...) in reading order and
update every "Hình X.Y" / "Bảng X.Y" reference (in any chapter) to match.

    python tools/renumber_rut_gon.py
"""
from __future__ import annotations

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "rut_gon"
FILES = [BASE / f"chuong_{n}.md" for n in range(1, 7)] + [BASE / "phu_luc.md"]
CAPTION = re.compile(r"^\*(Hình|Bảng) (\d+|[A-D])\.(\d+)\.", re.M)


def main() -> None:
    texts = {f: f.read_text(encoding="utf-8") for f in FILES}
    mapping: dict[tuple[str, str, str], str] = {}
    for f, s in texts.items():
        counters: dict[tuple[str, str], int] = {}
        for kind, chap, num in CAPTION.findall(s):
            counters[(kind, chap)] = counters.get((kind, chap), 0) + 1
            mapping[(kind, chap, num)] = str(counters[(kind, chap)])

    def ref(m):
        kind, chap, num = m.group(1), m.group(2), m.group(3)
        new = mapping.get((kind, chap, num))
        if new is None:
            raise SystemExit(f"reference to missing {kind} {chap}.{num}")
        return f"{kind} {chap}.{new}"

    for f, s in texts.items():
        # captions and references alike: "Hình 2.38", "Bảng 4.20"; "và 5.4" after a reference is handled below
        s = re.sub(r"(Hình|Bảng) (\d+|[A-D])\.(\d+)(?!\d)", ref, s)
        # A second number written without "Hình"/"Bảng" ("Hình 5.2 và 5.3") is not renumbered.
        f.write_text(s, encoding="utf-8", newline="\n")
    changed = {k: v for k, v in mapping.items() if k[2] != v}
    print(f"{len(mapping)} captions, {len(changed)} renumbered")


if __name__ == "__main__":
    main()
