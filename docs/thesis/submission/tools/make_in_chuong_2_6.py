"""Combine Chapter 2 with Chapters 3-6 of do_an_chuong_3_6.md into in_chuong_2_6.md.

    python tools/assemble_chuong_3_6.py && python tools/make_in_chuong_2_6.py
    python tools/build_do_an_form.py --source in_chuong_2_6.md --out DO_AN_IN_CHUONG_2_6 --pdf
"""
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

ch2 = (BASE / "chuong_2_thiet_ke.md").read_text(encoding="utf-8").strip()
rest = (BASE / "do_an_chuong_3_6.md").read_text(encoding="utf-8").strip()
rest = re.sub(r"(\n---\s*)?(\n<!-- PAGEBREAK -->\s*)?$", "", rest).rstrip()
(BASE / "in_chuong_2_6.md").write_text(ch2 + "\n\n<!-- PAGEBREAK -->\n\n" + rest + "\n", encoding="utf-8")
print("wrote in_chuong_2_6.md")
