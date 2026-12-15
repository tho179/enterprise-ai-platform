"""Build the print edition (cover + TOC + Chapter 3 + Chapter 4) in the layout of `Đồ án v1.pdf`.

The two cover pages are the first two pages of the group's original report, unchanged.
Layout copied from it: TOC / list of figures / list of tables without page numbers,
italic chapter header with a rule, page number bottom-right restarting at 1 on the
first chapter, black text, captions in italics below figures and tables.

    python tools/build_do_an_form.py --pdf
"""
from __future__ import annotations

import argparse
import math
import re
import shutil
import sys
from pathlib import Path

from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_docx as bd  # noqa: E402
import render_code_images as rci  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
SOURCE_MD = BASE / "rut_gon_chuong_2_6.md"   # built by build_rut_gon.py from rut_gon/
OUT_DOCX = BASE / "DO_AN_IN_CHUONG_2_6.docx"
OUT_MD = BASE / "DO_AN_IN_CHUONG_2_6.md"
COVER_DIR = BASE / "assets" / "cover"
FRONT_MD = BASE / "rut_gon" / "phan_dau.md"   # lời cảm ơn, danh mục viết tắt
CODE_DIR = BASE / "assets" / "code"

BLACK = RGBColor(0, 0, 0)
CAPTION_RE = re.compile(r"^\*{1,2}(Hình|Bảng) (?:\d+|[A-D])\.\d+\.")
# "> **Công thức 3.5.** $...$" after bold markers are stripped by clean_body.
FORMULA_RE = re.compile(r"^\**Công thức (\d+\.\d+)\.\**\s*(.*)$")

# Black text only; inline code without grey shading.
bd.COLOR_TEXT = bd.COLOR_MUTED = bd.COLOR_ACCENT = BLACK
_orig_borders = bd.set_table_borders
bd.set_table_borders = lambda table, color="A6A6A6", size=4: _orig_borders(table, "000000", 4)
bd.set_cell_shading = lambda cell, fill: None
bd.shade_run = lambda *a, **k: None
_RGB = bd.RGBColor
bd.RGBColor = lambda r, g, b: BLACK if (r, g, b) == (0x8B, 0x1A, 0x1A) else _RGB(r, g, b)
_orig_inline = bd.add_inline


def _inline_no_zwsp(*a, **k):
    if len(a) >= 9:
        a = a[:8] + (False,) + a[9:]
    else:
        k["code_break"] = False
    return _orig_inline(*a, **k)


bd.add_inline = _inline_no_zwsp
REFERENCES_TITLE = "TÀI LIỆU THAM KHẢO"
REFERENCE_RE = re.compile(r"^\[(\d{1,3})\]\s+(.*)$")


def _citation_link(paragraph, token, font=bd.FONT_BODY, size=None, bold=None, italic=None, color=None):
    """[n] in the text links to the bookmark ref_n on entry n of the reference list."""
    link = OxmlElement("w:hyperlink")
    link.set(qn("w:anchor"), f"ref_{token[1:-1]}")
    link.set(qn("w:history"), "1")
    run = paragraph.add_run(token)
    bd.set_run_font(run, font, size, bold, italic, color)
    link.append(run._r)
    paragraph._p.append(link)


bd.add_citation = _citation_link
_bookmark_id = [1000]


def _bookmark(paragraph, name):
    _bookmark_id[0] += 1
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(_bookmark_id[0]))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(_bookmark_id[0]))
    paragraph._p.insert(0, start)
    paragraph._p.append(end)
_orig_widths = bd.compute_table_widths


def _plain(cell: str) -> tuple[str, bool]:
    """Visible text of a cell and whether it is mostly inline code."""
    code = "".join(re.findall(r"`([^`]*)`", cell))
    text = re.sub(r"[*`]", "", re.sub(r"<br\s*/?>", " ", cell)).strip()
    return text, bool(code) and len(code) >= 0.6 * max(1, len(text))


def _word_cm(word: str, unit: float) -> float:
    """Printed width of one word: capitals and "_" are wider than the average letter
    `unit` stands for, so INFER_ENTITY_RESOLUTION needs far more than 23 units."""
    return sum(max(unit, 0.3) if ch.isupper() else max(unit, 0.24) if ch == "_" else unit
               for ch in word)


# Widths (cm) set by hand where a column of long names leaves the others too little:
# {first header cells: widths}.
FIXED_WIDTHS = {("Tiêu chí", "Confluence, Rovo"): [3.1, 2.5, 2.45, 1.6, 1.4, 3.0, 1.95],
                ("Mức", "Kiểm cái gì", "Làm thế nào"): [2.2, 4.1, 4.6, 3.8, 1.3],
                ("Sự kiện", "Dịch vụ phát"): [4.6, 5.0, 2.9, 3.5],
                ("Bảng", "Ràng buộc"): [4.75, 3.95, 7.3],
                ("Chức năng", "Lớp phân tích (biên; thực thể)"): [1.5, 3.6, 4.4, 3.0, 3.5],
                ("Mã", "Câu hỏi", "Vector"): [1.4, 7.0, 1.6, 1.5, 1.65, 1.45, 1.4]}


def _widths(rows, n_cols, total_cm=16.0, min_cm=1.8):
    """Column widths for 13 pt table text: every column is at least as wide as its
    longest word (bold in the header), so Word never breaks a word; the remaining
    width goes to the columns with the most text."""
    head = tuple(_plain(c)[0] for c in rows[0][:3])
    fixed = FIXED_WIDTHS.get(head) or FIXED_WIDTHS.get(head[:2])
    if fixed:
        return fixed
    per_char, per_char_bold, per_char_code, pad = 0.235, 0.29, 0.19, 0.6
    mins, needs = [], []
    for c in range(n_cols):
        col_min, col_len = 0.9, 1
        for r, row in enumerate(rows):
            if c >= len(row):
                continue
            text, is_code = _plain(row[c])
            unit = per_char_code if is_code else (per_char_bold if r == 0 else per_char)
            # Word may break after "-" and "/", so those split words too, except
            # between digits: a date such as 12/06/2012 has to fit on one line.
            words = re.split(r"(?<=[-/])(?!\d)|\s+", text.replace("‌", ""))
            longest = max((_word_cm(w, unit) for w in words), default=unit)
            col_min = max(col_min, longest + pad)
            if r > 0:
                col_len = max(col_len, len(text))
        mins.append(col_min)
        needs.append(col_len)
    if sum(mins) >= total_cm:
        return [m * total_cm / sum(mins) for m in mins]
    return _shortest_table(rows, n_cols, mins, total_cm, per_char, per_char_bold, per_char_code, pad)


def _shortest_table(rows, n_cols, mins, total_cm, per_char, per_char_bold, per_char_code, pad, step=0.1):
    """Hand out the width left over after `mins` in small steps, each to the column
    where it saves the most lines over the whole table: a short column such as
    "M1" keeps its minimum and the long-text column gets the rest."""
    cells = []
    for r, row in enumerate(rows):
        line = []
        for c in range(n_cols):
            text, is_code = _plain(row[c]) if c < len(row) else ("", False)
            unit = per_char_code if is_code else (per_char_bold if r == 0 else per_char)
            line.append((len(text), unit))
        cells.append(line)

    def height(widths):
        """Estimated number of text lines of the table (wrapping costs ~8 % extra)."""
        total = 0
        for line in cells:
            total += max(math.ceil(n * unit * 1.08 / max(0.1, w - pad)) if n else 1
                         for (n, unit), w in zip(line, widths))
        return total

    widths = list(mins)
    spare = total_cm - sum(widths)
    current = height(widths)
    look = 0.6
    while spare >= step - 1e-9:
        best, best_gain = None, 0.0
        for c in range(n_cols):
            trial = list(widths)
            trial[c] += min(look, spare)
            gain = (current - height(trial)) / min(look, spare)
            if gain > best_gain + 1e-9:
                best, best_gain = c, gain
        if best is None:
            break
        widths[best] += step
        spare -= step
        current = height(widths)
    if spare > 0:  # nothing shortens the table any more: give the rest to the text columns
        needs = [max(n for n, _ in (line[c] for line in cells[1:] or cells)) for c in range(n_cols)]
        widths = [w + spare * n / (sum(needs) or 1) for w, n in zip(widths, needs)]
    return widths


bd.compute_table_widths = _widths


M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
MML_NS = "http://www.w3.org/1998/Math/MathML"
MATH_FONT = "Cambria Math"   # Word stretches brackets and keeps digits upright only in a math font
FUNCTION_NAMES = {"min", "max", "log", "ln", "exp", "cos", "sin", "arg", "softmax"}


def _fences_to_mfenced(mathml):
    r"""\left( … \right) arrives as <mrow><mo fence form=prefix>(</mo> … <mo form=postfix>)</mo></mrow>;
    MML2OMML.XSL turns only <mfenced> into a delimiter that grows with its content."""
    from lxml import etree

    q = lambda tag: f"{{{MML_NS}}}{tag}"
    for row in list(mathml.iter(q("mrow"))):
        kids = list(row)
        if len(kids) < 2 or kids[0].tag != q("mo") or kids[0].get("form") != "prefix":
            continue
        # \left( … \right), or the lone "{" of \begin{cases}
        closed = kids[-1].tag == q("mo") and kids[-1].get("form") == "postfix"
        fenced = etree.Element(q("mfenced"), open=(kids[0].text or "").strip(),
                               close=(kids[-1].text or "").strip() if closed else "", separators="")
        inner = etree.SubElement(fenced, q("mrow"))
        for kid in kids[1:-1] if closed else kids[1:]:
            inner.append(kid)
        row.remove(kids[0])
        if closed:
            row.remove(kids[-1])
        row.append(fenced)
    # min, max written as an operator <mo>min</mo>: upright, like \mathrm
    for mo in list(mathml.iter(q("mo"))):
        if (mo.text or "").strip() in FUNCTION_NAMES:
            mo.tag = q("mi")
            mo.attrib.clear()
            mo.set("mathvariant", "normal")


def _tidy_omml(omml):
    """After MML2OMML: the term after a ∑ goes into its body (the XSL leaves the body
    empty), function names stay upright, every run uses the math font."""
    q = lambda tag: f"{{{M_NS}}}{tag}"
    for nary in list(omml.iter(q("nary"))):
        body = nary.find(q("e"))
        if body is not None and len(body) == 0:
            parent = nary.getparent()
            for sibling in list(nary.itersiblings()):
                parent.remove(sibling)
                body.append(sibling)
        grow = nary.find(f"{q('naryPr')}/{q('grow')}")
        if grow is not None:            # a ∑ keeps its size next to a tall fraction
            grow.set(q("val"), "0")
    for matrix in omml.iter(q("m")):   # rows of \begin{cases}: left-aligned columns
        first_row = matrix.find(q("mr"))
        mpr = matrix.find(q("mPr"))
        if mpr is None:
            mpr = OxmlElement("m:mPr")
            matrix.insert(0, mpr)
        mcs, mc, mc_pr = OxmlElement("m:mcs"), OxmlElement("m:mc"), OxmlElement("m:mcPr")
        for tag, val in (("m:count", str(len(first_row) if first_row is not None else 1)),
                         ("m:mcJc", "left")):
            el = OxmlElement(tag)
            el.set(qn("m:val"), val)
            mc_pr.append(el)
        mc.append(mc_pr)
        mcs.append(mc)
        mpr.append(mcs)
    runs = list(omml.iter(q("r")))
    for r, nxt in zip(runs, runs[1:]):
        # A minus sign right after "=": Word sets no space between them; add a hair space.
        t, t2 = r.find(q("t")), nxt.find(q("t"))
        if t is not None and t2 is not None and (t.text or "").endswith(("=", "≤", "≥")) \
                and (t2.text or "").startswith("−") and r.getnext() is nxt:
            t.text += "\u200a"
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for r in runs:
        t = r.find(q("t"))
        if t is None or not t.text:
            continue
        if re.search(r"[=≤≥]−", t.text):
            t.text = re.sub(r"([=≤≥])−", "\\1\u200a−", t.text)
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        if t.text != t.text.strip():
            # Word drops the space in \text{nếu } unless the run says to keep it.
            t.text = t.text.replace("\u00a0", " ")
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        if t.text.strip() in FUNCTION_NAMES:
            rpr = r.find(q("rPr"))
            if rpr is None:
                rpr = OxmlElement("m:rPr")
                r.insert(0, rpr)
            if rpr.find(q("sty")) is None and rpr.find(q("nor")) is None:
                sty = OxmlElement("m:sty")
                sty.set(qn("m:val"), "p")
                rpr.append(sty)


def _display_limits(omml):
    """A numbered (display) equation sets limits as LaTeX does: below and above a ∑
    that is not inside a fraction, and below arg max / min / max."""
    q = lambda tag: f"{{{M_NS}}}{tag}"
    for nary in omml.iter(q("nary")):
        if any(a.tag == q("f") for a in nary.iterancestors()):
            continue
        loc = nary.find(f"{q('naryPr')}/{q('limLoc')}")
        if loc is not None:
            loc.set(q("val"), "undOvr")
    for sub in list(omml.iter(q("sSub"))):
        base = sub.find(q("e"))
        name = "".join(t.text or "" for t in base.iter(q("t"))).replace(" ", "").replace(" ", "")
        if name not in {"argmax", "argmin", "max", "min"}:
            continue
        low = OxmlElement("m:limLow")
        e, lim = OxmlElement("m:e"), OxmlElement("m:lim")
        for kid in list(base):
            e.append(kid)
        for kid in list(sub.find(q("sub"))):
            lim.append(kid)
        low.append(e)
        low.append(lim)
        sub.getparent().replace(sub, low)


def _make_omml_clean(latex: str):
    r"""LaTeX → MathML → OMML, with what latex2mathml and Word's XSL get wrong put right:
    \arg\max appears verbatim, \ln n runs together as "lnn", \big( does not grow."""
    import latex2mathml.converter as l2m
    from lxml import etree

    if bd.OMML_TRANSFORM is None:
        return None
    latex = latex.replace("\\_", "_")
    latex = re.sub(r"\\arg\s*\\(min|max)", r"\\mathrm{arg\\,\1}", latex)
    latex = re.sub(r"\\(ln|log|exp)(?![a-zA-Z])\s*(?=[A-Za-z0-9\\])", r"\\\1\\,", latex)
    latex = re.sub(r"([A-Za-z])''", r"\1^{\\prime\\prime}", latex)
    latex = re.sub(r"([A-Za-z])'", r"\1^{\\prime}", latex)
    latex = re.sub(r"\\big\s*\(", r"\\left(", latex)
    latex = re.sub(r"\\big\s*\)", r"\\right)", latex)
    try:
        mathml = etree.fromstring(l2m.convert(latex).encode("utf-8"))
        _fences_to_mfenced(mathml)
        omml = bd.OMML_TRANSFORM(mathml).getroot()
    except Exception:
        return None
    _tidy_omml(omml)
    return omml


bd.make_omml = _make_omml_clean
_orig_set_omml_font = bd.set_omml_font
bd.set_omml_font = lambda omml, name=MATH_FONT: _orig_set_omml_font(omml, name)


ROT_DIR = BASE / "assets" / "rot"
ROTATE_GAIN = 1.3           # turn a VP diagram 90° when that prints it >= 30 % larger
ROTATE_GRAPHS = True        # always turn large Neo4j graph views (off with --compact)
COMPACT_GRAPH_H = None      # max height (cm) of a Neo4j figure; 12.5 with --compact
TABLE_PT = 13               # table text size; 12 with --compact
TABLE_KEEP_WHOLE = True     # keep every table on one page; off with --compact
SHORT_CELL = 16             # a column whose cells are all at most this long is centred
ROTATE_BELOW_PT = 0.0       # --compact: turn a VP diagram whose text prints smaller than this upright
PRINT_LONG_CM = 23.0        # long side of a rotated figure on the page


ROT_CAPTIONS: dict[str, str] = {}   # turned figure -> its caption (drawn into the picture)


def _tc_field(paragraph, caption: str) -> None:
    """A TC entry, so that the lists of figures and of tables are Word TOC fields with
    page numbers: "\f h" collects figures, "\f b" tables; level 4 has its own toc style."""
    text = re.sub(r"[`*]", "", caption).strip().rstrip(".").replace('"', '\\"')
    kind = "h" if text.startswith("Hình") else "b"
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f' TC "{text}" \\f {kind} \\l 4 '
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, end):
        run._r.append(el)


VP_SVG = Path(__file__).resolve().parent / "vp_gen" / "vp_svg"


def _text_share(stem: str) -> float | None:
    """Median font size of a Visual Paradigm diagram over its width, read from the SVG
    it was exported as: times the printed width in pt, the size its text prints at."""
    import statistics
    svg = VP_SVG / f"{stem}.svg"
    if not svg.exists():
        return None
    s = svg.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'<svg[^>]*\swidth="([\d.]+)', s)
    sizes = [float(x) for x in re.findall(r'font-size[=:]"?\s*([\d.]+)', s)]
    return statistics.median(sizes) / float(m.group(1)) if m and sizes else None


def rotate_wide_figures(body: str) -> str:
    """Turn wide Visual Paradigm figures 90° together with their caption.

    The caption is drawn into the picture (Times New Roman italic, 12 pt at print
    size) so both read when the page is turned clockwise; the Markdown caption line
    is dropped from the flow but stays in the list of figures (collected earlier)."""
    from PIL import Image, ImageDraw, ImageFont

    ROT_DIR.mkdir(parents=True, exist_ok=True)
    pattern = re.compile(r"!\[([^\]]*)\]\((assets/(?:vp|neo4j)/[^)]+\.png)\)\n\n(\*Hình (?:\d+|[A-D])\.\d+\.[^\n]*\*)\n")

    def repl(m):
        src = BASE / m.group(2)
        raw = Image.open(src)
        if raw.mode in ("RGBA", "LA", "P"):
            raw = raw.convert("RGBA")
            im = Image.new("RGB", raw.size, "white")
            im.paste(raw, mask=raw.split()[-1])   # Neo4j exports a transparent background
        else:
            im = raw.convert("RGB")
        # Large Neo4j graph views are always turned so they print 23 cm long.
        always = src.name.startswith("neo4j_g")
        # "{xoay}" in the alt text turns a figure whatever its width (small text upright).
        if "{xoay}" not in m.group(1) and not always:
            if m.group(2).startswith("assets/neo4j/"):
                return m.group(0)
            # Turn a VP diagram only when that prints it clearly larger (>= 30 %):
            # upright it gets 15.8 x 21.5 cm (or the "{h=…}" height), turned 23 x 15.8 cm.
            hint = re.search(r"\{h=([\d.]+)\}", m.group(1))
            upright = min(15.8 / im.width, (float(hint.group(1)) if hint else 21.5) / im.height)
            turned = min(15.8 / im.height, PRINT_LONG_CM / im.width)
            if turned < ROTATE_GAIN * upright:
                return m.group(0)
            if ROTATE_BELOW_PT:
                # Compact edition: turn only the diagrams too small to read upright;
                # each turned figure costs a page.
                share = _text_share(src.stem)
                if share is None or share * upright * im.width * 28.35 >= ROTATE_BELOW_PT:
                    return m.group(0)
            elif "{h=" in m.group(1):
                return m.group(0)       # a height hint asks for the figure upright
        if always:
            # Neo4j's export keeps the whole canvas; trim the empty margin around the graph.
            from PIL import ImageChops
            box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
            if box:
                pad = 40
                im = im.crop((max(0, box[0] - pad), max(0, box[1] - pad),
                              min(im.width, box[2] + pad), min(im.height, box[3] + pad)))
            # Keep whichever orientation prints the graph larger on a 15.8 x 23 cm area
            # (the caption takes ~1.5 cm of the height when upright).
            upright = min(15.8 / im.width, 21.5 / im.height)
            turned = min(15.8 / im.height, PRINT_LONG_CM / im.width)
            if upright >= turned or not ROTATE_GRAPHS:
                out = ROT_DIR / src.name
                im.save(out, optimize=True)
                return f"![{m.group(1)}]({out.relative_to(BASE).as_posix()})\n\n{m.group(3)}\n"
        caption = m.group(3).strip("*").strip().replace("`", "")     # drawn as text: no Markdown
        # "{dai=19}": print the turned figure 19 cm long instead of a full page, so that the
        # short text after it fits on the same page; never with text under 4 pt.
        long_cm = PRINT_LONG_CM
        short = re.search(r"\{dai=([\d.]+)\}", m.group(1))
        if short and not always:
            long_cm = float(short.group(1))
            share = _text_share(src.stem)
            if share is not None and share * long_cm * 28.35 < 4.0:
                sys.exit(f"{src.stem}: {{dai={short.group(1)}}} prints its text under 4 pt")
        px_per_cm = im.width / long_cm
        font = ImageFont.truetype(r"C:\Windows\Fonts\timesi.ttf", int(round(0.4233 * px_per_cm)))
        draw = ImageDraw.Draw(im)
        words, lines, cur = caption.split(), [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if draw.textlength(test, font=font) > im.width * 0.92 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = test
        lines.append(cur)
        line_h = int(font.size * 1.35)
        gap = int(0.45 * px_per_cm)
        canvas = Image.new("RGB", (im.width, im.height + gap + line_h * len(lines) + gap // 2), "white")
        canvas.paste(im, (0, 0))
        d = ImageDraw.Draw(canvas)
        y = im.height + gap
        for line in lines:
            d.text(((canvas.width - d.textlength(line, font=font)) / 2, y), line, font=font, fill="black")
            y += line_h
        out = ROT_DIR / src.name
        canvas.rotate(90, expand=True).save(out, optimize=True)
        ROT_CAPTIONS[out.relative_to(BASE).as_posix()] = caption
        return f"![rot|{long_cm}]({out.relative_to(BASE).as_posix()})\n"

    return pattern.sub(repl, body)


def _text_direction(cell, value: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in tc_pr.findall(qn("w:textDirection")):
        tc_pr.remove(old)
    el = OxmlElement("w:textDirection")
    el.set(qn("w:val"), value)
    tc_pr.append(el)


def _no_borders(cell) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tc_pr.append(borders)


# ---------------------------------------------------------------------------
# Text preparation
# ---------------------------------------------------------------------------

def move_table_captions_below(text: str) -> str:
    pattern = re.compile(r"(\*\*Bảng (?:\d+|[A-D])\.\d+\.[^\n]*\*\*)\n\n((?:\|[^\n]*\n)+)")
    return pattern.sub(lambda m: f"{m.group(2)}\n{m.group(1)}\n", text)


def _strip_marks(line: str) -> str:
    """Drop bold/italic markers outside inline code and formulas."""
    parts = re.split(r"(`[^`]*`|\$[^$]*\$)", line)
    for i in range(0, len(parts), 2):
        s = re.sub(r"\*\*(.+?)\*\*", r"\1", parts[i])
        s = re.sub(r"(?<![*\w])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![*\w])", r"\1", s)
        parts[i] = s
    return "".join(parts)


def clean_body(text: str) -> str:
    out, in_code = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        if in_code:
            out.append(line)
            continue
        s = line.strip()
        if s.startswith("*Nguồn: quét trực tiếp"):
            continue
        if s.startswith("*Kiểm tra ngày"):
            out.append("Cả 10 URL đều trả HTTP 200 và đã được nạp vào Neo4j.")
            continue
        if s.startswith("*Nguồn:") and "Learning rate" in s:
            s = re.sub(r"^\*Nguồn:.*?Điều lệ Công ty\.\s*", "", s).rstrip("*")
            out.append(_strip_marks(s))
            continue
        line = line.replace(
            "Để tránh tuyên bố quá mức, bảng dưới tách rõ **đã có code**, **đã kiểm thử** và **đã chạy trong môi trường thật**",
            "Bảng dưới tổng hợp trạng thái từng hạng mục: đã có code, đã kiểm thử, đã chạy thật",
        )
        if CAPTION_RE.match(s) or REFERENCE_RE.match(s):
            # captions are rendered in italics; reference entries keep the italic titles of IEEE style
            out.append(line)
            continue
        out.append(_strip_marks(line))
    return "\n".join(out) + "\n"


def collect_captions(text: str):
    figures, tables = [], []
    for line in text.splitlines():
        s = line.strip()
        if CAPTION_RE.match(s):
            plain = s.strip("*").strip().rstrip(".")
            (figures if plain.startswith("Hình") else tables).append(plain)
    return figures, tables


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------

def _in_toc(paragraph):
    r"""List the paragraph in the table of contents at chapter level (TOC switch \u)."""
    lvl = OxmlElement("w:outlineLvl")
    lvl.set(qn("w:val"), "0")
    paragraph._p.get_or_add_pPr().insert_element_before(
        lvl, "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")
    return paragraph


class FormDocx(bd.ThesisDocx):
    def __init__(self, md_path: Path, figures, tables):
        self.figures, self.tables = figures, tables
        self._chapters_started = 0
        self._rot = None
        # The base class sets these only after the front matter, which here has a table.
        self._landscape, self._text_width_cm = False, 16.0
        super().__init__(md_path, "Đồ án tốt nghiệp", header_text="")

    def _setup_styles(self):
        super()._setup_styles()
        st = self.doc.styles
        for name, size, bold, italic, align in [
            ("Heading 1", 14, True, False, WD_ALIGN_PARAGRAPH.CENTER),
            ("Heading 2", 13, True, False, WD_ALIGN_PARAGRAPH.LEFT),
            ("Heading 3", 13, True, True, WD_ALIGN_PARAGRAPH.LEFT),
            ("Heading 4", 13, False, True, WD_ALIGN_PARAGRAPH.LEFT),
        ]:
            bd.set_style_font(st[name], bd.FONT_BODY, size, bold, italic, BLACK)
            st[name].paragraph_format.alignment = align
        st["Heading 1"].paragraph_format.space_after = Pt(14)
        bd.set_style_font(st["Caption VN"], bd.FONT_BODY, 12, False, True, BLACK)
        bd.set_style_font(st["Quote Box"], bd.FONT_BODY, 12.5, False, False, BLACK)

    def _p(self, text="", size=14, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, after=0):
        p = self.doc.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(after), 1.15
        if getattr(self, "_break_before", False):
            pf.page_break_before, self._break_before = True, False
        if text:
            bd.set_run_font(p.add_run(text), bd.FONT_BODY, size, bold, False, BLACK)
        return p

    def _full_page_image(self, png: Path):
        s = self.doc.sections[-1]
        s.top_margin = s.bottom_margin = Cm(0.05)
        s.left_margin = s.right_margin = Cm(0.1)
        s.header_distance = s.footer_distance = Cm(0)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before = pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        p.add_run().add_picture(str(png), width=Cm(20.6))

    def _new_section(self):
        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._setup_page(section)
        bd.continue_page_numbering(section)
        return section

    def _add_cover(self):
        self._full_page_image(COVER_DIR / "bia_1_khung.png")   # the cover with frame_cover() drawn on it

    def _add_body_section(self):
        self._pending_break = False
        self._new_section()
        self._full_page_image(COVER_DIR / "bia_2.png")

        # Front matter numbered i, ii, … at the bottom right; Mở đầu restarts at 1.
        front_section = self._new_section()
        front_section.footer.is_linked_to_previous = False
        fp = front_section.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fp.paragraph_format.first_line_indent = Cm(0)
        bd.set_run_font(bd.add_field(fp, "PAGE", "i"), bd.FONT_BODY, 12, False, False, BLACK)
        pg = OxmlElement("w:pgNumType")
        pg.set(qn("w:fmt"), "lowerRoman")
        pg.set(qn("w:start"), "1")
        front_section._sectPr.append(pg)
        front = self._front_parts()
        self._acknowledgements(front["LỜI CẢM ƠN"])
        self._review_page("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN", "GIẢNG VIÊN HƯỚNG DẪN")
        self._review_page("NHẬN XÉT CỦA GIẢNG VIÊN PHẢN BIỆN", "GIẢNG VIÊN PHẢN BIỆN")

        self._page_break()
        self._p("MỤC LỤC", 14, True, after=12)
        toc = self._p("", align=WD_ALIGN_PARAGRAPH.LEFT)
        toc.paragraph_format.line_spacing = 1.0
        bd.add_field(toc, r'TOC \o "1-3" \h \z \u', "Cập nhật mục lục: chuột phải → Update Field.")
        self._list_page("DANH MỤC HÌNH VẼ", self.figures)
        self._list_page("DANH MỤC BẢNG BIỂU", self.tables)
        self._page_break()
        _in_toc(self._p("DANH MỤC THUẬT NGỮ VIẾT TẮT", 14, True, after=12))
        self._parse_table([ln.strip() for ln in front["DANH MỤC THUẬT NGỮ VIẾT TẮT"].splitlines()
                           if ln.strip().startswith("|")])

    @staticmethod
    def _front_parts() -> dict[str, str]:
        """Sections of rut_gon/phan_dau.md, keyed by their "# " title."""
        parts = {}
        for block in re.split(r"^# ", FRONT_MD.read_text(encoding="utf-8"), flags=re.M)[1:]:
            title, _, body = block.partition("\n")
            parts[title.strip()] = body.strip()
        return parts

    def _page_break(self):
        """Start the next paragraph made by _p on a new page. A separate paragraph holding
        the break would leave an empty page when the previous page is exactly full."""
        self._break_before = True

    def _signature(self, lines, before=12):
        """A block centred in the right half of the page (place and date, who signs)."""
        for i, line in enumerate(lines):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = p.paragraph_format
            pf.left_indent, pf.first_line_indent = Cm(7.5), Cm(0)
            pf.space_before, pf.space_after, pf.line_spacing = Pt(before if i == 0 else 0), Pt(2), 1.15
            bd.add_inline(p, line)

    def _acknowledgements(self, body: str):
        """LỜI CẢM ƠN: paragraphs of body text; lines starting "SIGN:" form the signature."""
        self._p("LỜI CẢM ƠN", 14, True, after=12)
        signature = []
        for block in re.split(r"\n\s*\n", body):
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            signature += [ln[5:].strip() for ln in lines if ln.startswith("SIGN:")]
            text = " ".join(ln for ln in lines if not ln.startswith("SIGN:"))
            if text:
                bd.add_inline(self._new_para("Normal"), text)
        self._signature(signature)

    def _review_page(self, title: str, signer: str):
        """Blank review form for a lecturer: dotted lines to write on, mark, signature."""
        self._page_break()
        self._p(title, 14, True, after=14)
        right = Cm(16)                                   # text width: 21 cm − 3 cm − 2 cm
        for _ in range(17):
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(0), 1.5
            pf.tab_stops.add_tab_stop(right, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            bd.set_run_font(p.add_run("\t"), bd.FONT_BODY, 13, False, False, BLACK)
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent, pf.space_before = Cm(0), Pt(10)
        pf.tab_stops.add_tab_stop(Cm(5.5), WD_TAB_ALIGNMENT.LEFT, WD_TAB_LEADER.DOTS)
        pf.tab_stops.add_tab_stop(right, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        bd.set_run_font(p.add_run("Điểm: "), bd.FONT_BODY, 13, True, False, BLACK)
        bd.set_run_font(p.add_run("\t (bằng chữ: \t)"), bd.FONT_BODY, 13, False, False, BLACK)
        self._signature(["*Hà Nội, ngày …… tháng …… năm 2026*", f"**CÁN BỘ – {signer}**",
                         "*(Ký, ghi rõ họ tên)*"], before=18)

    def _list_page(self, title, items):
        # The title starts the page itself: a paragraph holding only the break left an
        # empty page whenever the contents filled the page before it.
        self._page_break()
        _in_toc(self._p(title, 14, True, after=12))
        kind = "h" if "HÌNH" in title else "b"
        lst = self.doc.add_paragraph()
        bd.add_field(lst, f"TOC \\h \\z \\f {kind}", items[0] if items else "")

    def _begin_chapter(self, text: str):
        m = re.match(r"CHƯƠNG\s+(\d+):\s*(.*)", text)
        label = f"CHƯƠNG {m.group(1)}: {m.group(2).split(':')[0].strip()}" if m else text
        section = self._new_section()
        section.header.is_linked_to_previous = False
        section.footer.is_linked_to_previous = False
        hp = section.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        hp.paragraph_format.first_line_indent = Cm(0)
        hp.paragraph_format.space_after = Pt(2)
        bd.set_run_font(hp.add_run(label), bd.FONT_BODY, 10.5, False, True, BLACK)
        bd.border_paragraph(hp, "bottom", "000000", 6, 1)
        fp = section.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fp.paragraph_format.first_line_indent = Cm(0)
        bd.set_run_font(bd.add_field(fp, "PAGE", "1"), bd.FONT_BODY, 12, False, False, BLACK)
        if self._chapters_started == 0:
            bd.set_page_number_start(section, 1)
        self._chapters_started += 1
        self._pending_break = False

    # Indents (cm) that make the outline a staircase: x.y at the margin, x.y.z one
    # step in, an unnumbered fourth level and the a) b) parts two steps in, bullets
    # one step further than the part or heading they belong to.
    INDENT_H3, INDENT_H4, INDENT_PART, BULLET_STEP, BULLET_HANG = 0.5, 1.0, 1.0, 0.5, 0.5

    # Text under a heading is an ordinary paragraph (first line 1 cm, then the margin,
    # like the tables and figures around it). Text inside an a) b) part stays in a
    # block under its label (PART_BLOCK) until the next label or heading, also after a
    # table or figure inside the part and for the closing line pointing to the
    # appendix; PART_FIRST_LINE marks a new paragraph there.
    PART_BLOCK, PART_FIRST_LINE, FIRST_LINE = 1.0, 0.75, 1.0

    def _before_save(self):
        from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
        in_part, body = False, False
        paras = self.doc.paragraphs
        for idx, p in enumerate(paras):
            style = p.style.name if p.style is not None else ""
            pf = p.paragraph_format
            text = p.text
            if style == "Heading 1":
                title = text.strip().upper()
                body = title == "MỞ ĐẦU" or title.startswith("CHƯƠNG") or title.startswith("KẾT LUẬN") or title == "PHỤ LỤC"
            if style.startswith("Heading"):
                in_part = False
                if style == "Heading 3":
                    pf.left_indent = Cm(self.INDENT_H3)
                elif style == "Heading 4":
                    pf.left_indent = Cm(self.INDENT_H4)
                    in_part = True        # its text and bullets go one step further in
                continue
            first = pf.first_line_indent
            if first is not None and abs(first.cm + 0.4) < 0.01 and re.match(r"(• |\d+\. )", text):
                level = round(((pf.left_indent.cm if pf.left_indent is not None else 0.75) - 0.75) / 0.6)
                glyph = (self.INDENT_PART + self.BULLET_STEP if in_part else self.INDENT_PART) + self.BULLET_STEP * level
                pf.left_indent = Cm(glyph + self.BULLET_HANG)
                pf.first_line_indent = Cm(-self.BULLET_HANG)
                continue
            if style == "Caption VN" or p._p.xpath(".//w:drawing"):
                continue          # a table or figure stays inside its part
            if not body or style != "Normal" or not text.strip():
                continue
            if pf.alignment == AL.CENTER or (p._p.xpath(".//m:oMath") and re.match(r"Công thức (?:\d+|[A-D])\.\d+\.\s*$", text)):
                continue          # display equations; text with inline math is indented like any text
            if text.startswith("• ") and pf.keep_with_next and all(r.bold for r in p.runs if r.text.strip()):
                in_part = False   # a bold part title of MỞ ĐẦU acts as a heading
                continue
            if re.match(r"[a-zđ]\) ", text):
                # The label line stands at the block, bold and kept with its text; what
                # follows it belongs to the part and goes one step in.
                in_part = True
                pf.left_indent, pf.first_line_indent = Cm(self.PART_BLOCK), Cm(0)
                pf.keep_with_next = True
                pf.line_spacing, pf.space_before, pf.space_after = 1.15, Pt(6), Pt(3)
                for run in p.runs:
                    run.bold = True
                continue
            if in_part:
                pf.left_indent, pf.first_line_indent = Cm(self.PART_BLOCK), Cm(self.PART_FIRST_LINE)
            else:
                pf.left_indent, pf.first_line_indent = Cm(0), Cm(self.FIRST_LINE)

    def _heading(self, level, text):
        if level == 2 and text.startswith("• "):
            # A bulleted part of MỞ ĐẦU: looks like a Heading 2 (13 pt bold, 12/6 pt,
            # kept with the next paragraph) but is a body paragraph, so the table of
            # contents leaves it out.
            p = self._new_para("Normal")
            pf = p.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.space_before, pf.space_after = Pt(12), Pt(6)
            pf.keep_with_next = True
            bd.set_run_font(p.add_run(text), bd.FONT_BODY, 13, True, False, BLACK)
            return
        if level == 1:
            text = re.sub(r"^(CHƯƠNG\s+\d+)\.\s*", r"\1: ", text)
            self._begin_chapter(text)
            self._references = text.strip().upper() == REFERENCES_TITLE
        super()._heading(level, text)

    def _reference(self, number, rest):
        """One entry of the reference list: hanging indent, bookmark ref_n for the [n] links."""
        p = self._new_para("Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT     # a long web address must not stretch the line above it
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        bd.set_run_font(p.add_run(f"[{number}]\t"), bd.FONT_BODY, None, None, None, BLACK)
        # A web address at the end ("*https://...*") is written in italics and opens on a click.
        m = re.search(r"\s*\*(https?://[^*\s]+)\*\s*$", rest)
        bd.add_inline(p, rest[:m.start()] + " " if m else rest)
        if m:
            from docx.opc.constants import RELATIONSHIP_TYPE as RT
            link = OxmlElement("w:hyperlink")
            link.set(qn("r:id"), p.part.relate_to(m.group(1), RT.HYPERLINK, is_external=True))
            link.set(qn("w:history"), "1")
            run = p.add_run(m.group(1))
            bd.set_run_font(run, bd.FONT_BODY, None, None, True, BLACK)
            link.append(run._r)
            p._p.append(link)
        _bookmark(p, f"ref_{number}")

    def _flush(self, buffer):
        if not buffer:
            return
        text = " ".join(buffer).strip()
        buffer.clear()
        if not text:
            return
        if getattr(self, "_rot", None) is not None:
            if CAPTION_RE.match(text) and self._rot["caption"] is None:
                self._rot["caption"] = text
            else:
                self._rot["notes"].append(text)
            return
        ref = REFERENCE_RE.match(text) if getattr(self, "_references", False) else None
        if ref:
            self._reference(ref.group(1), ref.group(2))
            return
        if CAPTION_RE.match(text):
            p = self._new_para("Caption VN")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            bd.add_inline(p, text.strip("*").strip(), italic=True, size=12, color=BLACK)
            _tc_field(p, text.strip("*"))
            return
        bd.add_inline(self._new_para("Normal"), text)

    def _image(self, alt, rel_path):
        if alt == "rot" or alt.startswith("rot|"):
            from PIL import Image as _Img
            path = (self.base_dir / rel_path).resolve()
            w, h = _Img.open(path).size
            long_cm = float(alt.split("|")[1]) if "|" in alt else PRINT_LONG_CM
            width_cm = min(15.8, long_cm * w / h)
            p = self._new_para()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.0
            p.add_run().add_picture(str(path), width=Cm(width_cm))
            if rel_path in ROT_CAPTIONS:
                _tc_field(p, ROT_CAPTIONS[rel_path])
            return
        if alt.startswith("code"):
            width_px = int(alt.split("|")[1]) if "|" in alt else 700
            p = self._new_para()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.0
            p.add_run().add_picture(str((self.base_dir / rel_path).resolve()),
                                    width=Cm(min(width_px * rci.PX_TO_CM, 15.8)))
            p.paragraph_format.keep_with_next = True   # the caption follows
            return
        saved = self._max_img_h
        # "![alt {h=9.5}](...)": cap this figure at 9.5 cm high, so that it fits
        # the space left on the page before it instead of leaving that space blank.
        alt = re.sub(r"\s*\{dai=[\d.]+\}", "", alt)
        hint = re.search(r"\s*\{h=([\d.]+)\}\s*$", alt)
        if hint:
            alt = alt[:hint.start()]
            self._max_img_h = min(self._max_img_h, float(hint.group(1)))
        if COMPACT_GRAPH_H and "neo4j" in rel_path:
            # Graph views read well smaller; at full height each one took a page.
            self._max_img_h = min(self._max_img_h, COMPACT_GRAPH_H)
        super()._image(alt, rel_path)
        self._max_img_h = saved
        self.doc.paragraphs[-1].paragraph_format.keep_with_next = True

    def _table(self, rows, aligns):
        if getattr(self, "_rot", None) is not None:
            self._rot["rows"] = rows
            return
        super()._table(rows, aligns)
        table = self.doc.tables[-1]
        for cell in table.rows[0].cells:
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        # A column of short values (numbers, codes, labels, results) is centred; a
        # column holding sentences or several lines stays left-aligned for reading.
        for c in range(len(table.columns)):
            body = [r[c] if c < len(r) else "" for r in rows[1:]]
            short = all(not re.search(r"<br\s*/?>", v)
                        and (len(_plain(v)[0]) <= SHORT_CELL or len(re.findall(r"[^\W\d_]", _plain(v)[0])) <= 3)
                        for v in body)                # short, or a figure such as 5.025.000.000.000
            align = WD_ALIGN_PARAGRAPH.CENTER if short else WD_ALIGN_PARAGRAPH.LEFT
            for row in table.rows[1:]:
                for p in row.cells[c].paragraphs:
                    p.alignment = align
        # Same type as the body text: Times New Roman.
        m_ns = "http://schemas.openxmlformats.org/officeDocument/2006/math"
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.line_spacing = 1.1
                    for run in p.runs:
                        run.font.name = bd.FONT_BODY
                        run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), bd.FONT_BODY)
                        run.font.size = Pt(TABLE_PT)
                    for omml in p._p.iter(f"{{{m_ns}}}oMath"):
                        bd.set_omml_size(omml, TABLE_PT)
        # Keep each table on one page together with its caption (which follows it);
        # a table longer than a page repeats its header row instead.
        for i, row in enumerate(table.rows):
            tr_pr = row._tr.get_or_add_trPr()
            # Compact: a tall row (a scenario's main flow) may break across pages
            # instead of leaving the rest of the page empty.
            if TABLE_KEEP_WHOLE or i == 0:
                tr_pr.append(OxmlElement("w:cantSplit"))
            if i == 0:
                tr_pr.append(OxmlElement("w:tblHeader"))
            # Compact: a table may run on to the next page (header row repeats);
            # only its last rows stay with the caption.
            if TABLE_KEEP_WHOLE or i == 0 or i == len(table.rows) - 1:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        p.paragraph_format.keep_with_next = True
        # The spacer paragraph the base builder adds after every table sits between
        # the table and its caption: it must not allow a page break either.
        spacer = self.doc.paragraphs[-1]
        spacer.paragraph_format.keep_with_next = True
        if self._landscape:
            for row in table.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        p.paragraph_format.space_before = Pt(5)
                        p.paragraph_format.space_after = Pt(5)
                        for run in p.runs:
                            run.font.size = Pt(9) if run.font.name == bd.FONT_CODE else Pt(10.5)

    def _quote(self, line):
        m = FORMULA_RE.match(line.strip())
        if m and "$" in m.group(2):
            self._formula(m.group(1), m.group(2))
            return
        p = self._new_para("Quote Box")
        p.paragraph_format.left_indent = Cm(0.6)
        bd.border_paragraph(p, "left", "7F7F7F", 18, 8)
        bd.add_inline(p, line)

    def _formula(self, number: str, body: str):
        """Display equations: one centred line per equation, number (N.M) at the right
        of the last line, laid out in a borderless two-column table. Text written after
        the equations ("trong đó ...") becomes a normal paragraph below."""
        parts = re.split(r"(\$[^$]+\$)", body)
        equations, tail = [], ""
        for i, part in enumerate(parts):
            if part.startswith("$") and part.endswith("$") and len(part) > 2:
                if tail.strip(" ;,.") and equations:
                    # prose between equations: keep it (and the rest) as the explanation
                    tail = "".join(parts[i - 1:])
                    break
                equations.append(part[1:-1].strip())
                tail = ""
            else:
                tail += part
        tail = tail.strip().lstrip(";,").strip()

        # Three columns: an empty one as wide as the number column, the equation, the
        # number. The equation is then centred on the text block, not left of it.
        table = self.doc.add_table(rows=len(equations), cols=3)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        tbl_pr = table._tbl.tblPr
        borders = tbl_pr.find(qn("w:tblBorders"))
        if borders is None:
            borders = OxmlElement("w:tblBorders")
            tbl_pr.append(borders)
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "nil")
            borders.append(el)
        widths = (Cm(1.6), Cm(12.8), Cm(1.6))
        tbl_w = tbl_pr.find(qn("w:tblW"))
        if tbl_w is None:
            tbl_w = OxmlElement("w:tblW")
            tbl_pr.append(tbl_w)
        tbl_w.set(qn("w:w"), str(sum(int(w.twips) for w in widths)))
        tbl_w.set(qn("w:type"), "dxa")
        for col, w in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths):
            col.set(qn("w:w"), str(int(w.twips)))
        for r, latex in enumerate(equations):
            row = table.rows[r]
            for c, cell in enumerate(row.cells):
                cell.width = widths[c]
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                p = cell.paragraphs[0]
                pf = p.paragraph_format
                pf.first_line_indent = Cm(0)
                pf.left_indent = pf.right_indent = Cm(0)
                pf.space_before, pf.space_after, pf.line_spacing = Pt(4), Pt(4), 1.0
            eq_p = row.cells[1].paragraphs[0]
            eq_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            omml = bd.make_omml(latex)
            if omml is None:
                bd.add_math(eq_p, latex, size=13)
            else:
                _display_limits(omml)
                bd.set_omml_size(omml, 13)
                para = OxmlElement("m:oMathPara")
                ppr = OxmlElement("m:oMathParaPr")
                jc = OxmlElement("m:jc")
                jc.set(qn("m:val"), "center")
                ppr.append(jc)
                para.append(ppr)
                inner = omml if omml.tag.endswith("}oMath") else omml.find(qn("m:oMath"))
                para.append(inner if inner is not None else omml)
                eq_p._p.append(para)
            num_p = row.cells[2].paragraphs[0]
            num_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if r == len(equations) - 1:
                bd.set_run_font(num_p.add_run(f"({number})"), bd.FONT_BODY, 13, False, False, BLACK)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(0)
        self.doc.paragraphs[-1].paragraph_format.line_spacing = 0.6
        if tail:
            text = tail[0].upper() + tail[1:]
            bd.add_inline(self._new_para("Normal"), text)

    # ---- rotated blocks (no landscape pages) ------------------------------
    # "<!-- LANDSCAPE:START/END -->" now means: turn the enclosed table 90° on a
    # portrait page. The table is transposed and every cell is written bottom-to-top,
    # so turning the page clockwise shows the original table; its caption becomes a
    # column on the right (= below the table once the page is turned).

    def _start_landscape(self):
        self._rot = {"rows": None, "caption": None, "notes": []}

    def _end_landscape(self):
        rot, self._rot = self._rot, None
        if rot and rot["rows"]:
            self._rotated_table(rot)

    def _rotated_table(self, rot):
        from docx.enum.table import WD_ROW_HEIGHT_RULE

        rows = rot["rows"]
        n_src_cols = len(rows[0])
        # Length of each page row (= width of a source column once the page is turned).
        # Cells are written bottom-to-top, so the text can only grow in length, never
        # in the number of lines, which is fixed by the page column width (~4 lines of
        # 13 pt). Each row therefore gets room for its longest cell in at most 4 lines,
        # and at least the longest header word in bold (~0.26 cm per character).
        mins, needs = [], []
        for k in range(n_src_cols):
            head = re.sub(r"[*`]", "", rows[0][k])
            cells = [re.sub(r"[*`]", "", r[k]) for r in rows[1:]]
            head_word = max((len(w) for w in head.split()), default=4)
            data_word = max((len(w) for c in cells for w in re.split(r"[\s/-]+", c)), default=4)
            mins.append(max(0.27 * head_word + 0.5, 0.235 * data_word + 0.5))
            needs.append(0.235 * max(len(c) for c in cells) / 4 + 0.4)
        budget = 23.5
        spare = max(0.0, budget - sum(mins))
        extra_need = [max(0.0, nd - mn) for nd, mn in zip(needs, mins)]
        total_extra = sum(extra_need) or 1.0
        widths = [mn + spare * e / total_extra for mn, e in zip(mins, extra_need)]
        scale = budget / sum(widths)
        extra = [t for t in [rot["caption"]] + rot["notes"] if t]
        brk = self.doc.add_paragraph()
        brk.add_run().add_break(WD_BREAK.PAGE)
        brk.paragraph_format.space_after = Pt(0)
        brk.paragraph_format.line_spacing = 1.0
        table = self.doc.add_table(rows=n_src_cols, cols=len(rows) + len(extra))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        bd.set_table_borders(table)
        side_w = 1.25
        data_w = (16.0 - side_w * len(extra)) / len(rows)
        for i in range(n_src_cols):
            src_col = n_src_cols - 1 - i            # first source column at the bottom
            row = table.rows[i]
            row.height = Cm(widths[src_col] * scale)
            row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
            tr_pr = row._tr.get_or_add_trPr()
            tr_pr.append(OxmlElement("w:cantSplit"))
            for j, src_row in enumerate(rows):
                cell = row.cells[j]
                cell.width = Cm(data_w)
                _text_direction(cell, "btLr")
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                p = cell.paragraphs[0]
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.0
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j == 0 else WD_ALIGN_PARAGRAPH.LEFT
                text = src_row[src_col].strip()
                bd.add_inline(p, text, bold=True if j == 0 else None, size=13, color=BLACK)
        for k, text in enumerate(extra):
            col = len(rows) + k
            top, bottom = table.cell(0, col), table.cell(n_src_cols - 1, col)
            merged = top.merge(bottom)
            for r in range(n_src_cols):
                table.cell(r, col).width = Cm(side_w)
            _text_direction(merged, "btLr")
            merged.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            _no_borders(merged)
            p = merged.paragraphs[0]
            for extra_p in merged.paragraphs[1:]:
                extra_p._p.getparent().remove(extra_p._p)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            is_caption = k == 0 and rot["caption"] is not None
            bd.add_inline(p, text.strip("*").strip(), italic=True, size=12 if is_caption else 10.5, color=BLACK)
        self._pending_break = True

    def _rule(self):
        return None


# ---------------------------------------------------------------------------
# PDF export
# ---------------------------------------------------------------------------

def restore_full_resolution(pdf_path: Path, sources: list[Path]) -> None:
    """Word's PDF export downsamples pictures to ~200 dpi with no option to stop it.
    Put the original files back: each embedded image is matched to its source file
    by comparing 48x48 grey thumbnails, then replaced in place (same position/size)."""
    import fitz
    from PIL import Image, ImageChops, ImageStat

    def thumb(img):
        return img.convert("L").resize((48, 48), Image.BILINEAR)

    cands = []
    for src in dict.fromkeys(sources):
        if src.exists():
            im = Image.open(src)
            cands.append((src, im.width / im.height, im.width, thumb(im)))
    doc = fitz.open(str(pdf_path))
    done, replaced = set(), 0
    for page in doc:
        # skip the cover pages: their near-blank picture can otherwise match a
        # mostly-white diagram of the same aspect ratio and get replaced by it
        # (the drawn cover's spaces come back as no-break spaces)
        if page.number < 2 or "HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG" in page.get_text().replace("\xa0", " "):
            continue
        for info in page.get_images(full=True):
            xref, w, h = info[0], info[2], info[3]
            if xref in done or w < 300:
                continue
            done.add(xref)
            try:
                pix = fitz.Pixmap(doc, xref)
                if pix.alpha or pix.n > 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                emb = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            except Exception:
                continue
            t = thumb(emb)
            if ImageStat.Stat(t).stddev[0] < 4:
                continue  # blank picture, nothing to restore
            # The closest source among all of them, then restore only if that one is larger.
            # Leaving out the sources that are not larger before matching let another figure
            # of the same shape and colours win (a use case diagram in place of another).
            best = None
            for src, ratio, width, ct in cands:
                if abs(ratio - w / h) / ratio > 0.02:
                    continue
                diff = ImageStat.Stat(ImageChops.difference(t, ct)).mean[0]
                if best is None or diff < best[0]:
                    best = (diff, src, width)
            if best and best[0] < 12 and best[2] > w:
                page.replace_image(xref, filename=str(best[1]))
                replaced += 1
    tmp = pdf_path.with_name(pdf_path.stem + "_hires.pdf")
    doc.save(str(tmp), garbage=3, deflate=True)
    doc.close()
    # a freshly written file is often held briefly by the virus scanner on Windows
    import os, time
    for attempt in range(20):
        try:
            os.replace(tmp, pdf_path)
            break
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.5)
    print(f"restored {replaced} images at full resolution")


def fit_display_equations(doc, min_size: float = 9.0) -> None:
    """Shrink display equations that Word wraps onto a second line until they fit
    on one line (measured by Word's own layout, line numbers of first/last char)."""
    wd_line = 10  # wdFirstCharacterLineNumber
    shrunk = 0
    for i in range(1, doc.OMaths.Count + 1):
        om = doc.OMaths(i)
        if om.Type != 0:  # 0 = display (our numbered formulas); skip inline math
            continue
        rng = om.Range
        size = rng.Font.Size if 1 < rng.Font.Size < 100 else 13.0
        while size > min_size:
            first = rng.Characters.First.Information(wd_line)
            last = rng.Characters.Last.Information(wd_line)
            if first == last:
                break
            size -= 0.5
            rng.Font.Size = size
            doc.Repaginate()
        if size < 13:
            shrunk += 1
    print(f"display equations shrunk to one line: {shrunk}")


def tab_toc_numbers(doc) -> None:
    """In the table of contents, a tab instead of the space after "CHƯƠNG n:" and after
    a section number, so the hanging indent of the toc styles makes a number column."""
    patterns = [
        r"(CHƯƠNG [0-9]{1,2}:) ",
        r"<([0-9]{1,2}.[0-9]{1,2}.[0-9]{1,2}.) ",
        r"<([0-9]{1,2}.[0-9]{1,2}.) ",
        r"<([0-9]{1,2}.) ",
    ]
    for toc in [doc.TablesOfContents(1)]:    # the lists of figures and tables keep their spaces
        for pattern in patterns:
            rng = toc.Range
            find = rng.Find
            find.ClearFormatting()
            find.Replacement.ClearFormatting()
            # Execute(FindText, MatchCase, MatchWholeWord, MatchWildcards, MatchSoundsLike,
            #         MatchAllWordForms, Forward, Wrap=wdFindStop, Format, ReplaceWith, Replace=wdReplaceAll)
            find.Execute(pattern, True, False, True, False, False, True, 0, False, r"\1^t", 2)
        # Top-level entries without a chapter number (MỞ ĐẦU, KẾT LUẬN...) take no hanging
        # indent: in a short one the tab before the page number would stop at the indent.
        for k in range(1, toc.Range.Paragraphs.Count + 1):
            par = toc.Range.Paragraphs(k)
            if par.Style.NameLocal.lower() == "toc 1" and not par.Range.Text.startswith("CHƯƠNG"):
                par.LeftIndent = 0
                par.FirstLineIndent = 0


def soft_break_identifiers(body: str) -> str:
    """In table rows, a long `CODE_NAME` may break after an underscore instead of in
    the middle of a word when its column is narrow. Word's "no-width optional break"
    is U+200C; a zero-width space (U+200B) is not a break point there."""
    def code(m):
        t = m.group(0)
        return t.replace("_", "_‌") if len(t) > 16 else t
    return "\n".join(re.sub(r"`[^`]+`", code, line) if line.startswith("|") else line
                     for line in body.split("\n"))


SYMBOL_CHARS = "∈∉"   # not in Times New Roman: Word would fall back to an East Asian font


def fix_symbol_fonts(docx_path: Path) -> None:
    """Put each symbol Times New Roman lacks into its own run set in Cambria Math."""
    import copy
    from docx import Document

    d = Document(str(docx_path))
    body = d.element.body
    changed = 0
    for r in list(body.iter(qn("w:r"))):
        t = r.find(qn("w:t"))
        if t is None or not t.text or not any(c in t.text for c in SYMBOL_CHARS):
            continue
        parts = re.split(f"([{SYMBOL_CHARS}])", t.text)
        for part in [x for x in parts if x]:
            nr = copy.deepcopy(r)
            nt = nr.find(qn("w:t"))
            nt.text = part
            nt.set(qn("xml:space"), "preserve")
            if part in SYMBOL_CHARS:
                rpr = nr.find(qn("w:rPr"))
                if rpr is None:
                    rpr = OxmlElement("w:rPr")
                    nr.insert(0, rpr)
                fonts = rpr.find(qn("w:rFonts"))
                if fonts is None:
                    fonts = OxmlElement("w:rFonts")
                    rpr.insert(0, fonts)
                for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                    fonts.set(qn(a), "Cambria Math")
            r.addprevious(nr)
        r.getparent().remove(r)
        changed += 1
    if changed:
        d.save(str(docx_path))
        print(f"symbol runs set in Cambria Math: {changed}")


def export_pdf(docx_path: Path):
    import fitz
    import win32com.client
    from docx import Document

    pdf = docx_path.with_suffix(".pdf")
    try:    # a PDF open in a viewer cannot be replaced: write next to it instead
        if pdf.exists():
            with open(pdf, "r+b"):
                pass
    except PermissionError:
        pdf = pdf.with_name(pdf.stem + "_moi.pdf")
        print(f"{docx_path.with_suffix('.pdf').name} is open in another program; writing {pdf.name}")
    tmp = docx_path.with_name(docx_path.stem + "_export.docx")
    shutil.copy2(docx_path, tmp)
    d = Document(str(tmp))
    for el in d.settings.element.findall(qn("w:updateFields")):
        d.settings.element.remove(el)
    # Keep figures at full resolution (Word otherwise downsamples to 220 ppi on save).
    if d.settings.element.find(qn("w:doNotAutoCompressPictures")) is None:
        d.settings.element.append(OxmlElement("w:doNotAutoCompressPictures"))
    d.save(str(tmp))
    word = doc = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(tmp), ReadOnly=False, AddToRecentFiles=False)

        def update_toc():
            for field in doc.Fields:
                if field.Type == 13:
                    field.Update()

        fit_display_equations(doc)
        update_toc()
        # Only chapter lines are bold; every level is 13 pt. The number of a section sits
        # in its own column (hanging indent, tab after the number), so titles line up.
        # (bold, left cm, hanging cm, right cm, space before pt, space after pt)
        fmt = {
            "toc 1": (True, 2.9, 2.9, 1.2, 8, 2),
            "toc 2": (False, 1.7, 1.1, 1.2, 0, 1),
            "toc 3": (False, 3.2, 1.5, 1.2, 0, 1),
            "toc 4": (False, 0, 0, 1.2, 0, 6),      # lists of figures and of tables
        }
        # By built-in id (wdStyleTOC1 = -20 … wdStyleTOC4 = -23).
        for key, (bold, indent, hang, right, before, after) in fmt.items():
            style = doc.Styles(-19 - int(key[-1]))
            style.Font.Name = "Times New Roman"
            style.Font.Size = 13
            style.Font.Bold = bold
            style.Font.Color = 0
            style.ParagraphFormat.Alignment = 0
            # The template indents these styles in character units (w:leftChars),
            # which win over an indent in points: clear them first.
            style.ParagraphFormat.CharacterUnitLeftIndent = 0
            style.ParagraphFormat.CharacterUnitFirstLineIndent = 0
            style.ParagraphFormat.CharacterUnitRightIndent = 0
            if True:
                style.ParagraphFormat.LeftIndent = (indent * 28.3465)
                style.ParagraphFormat.FirstLineIndent = -(hang * 28.3465)
                style.ParagraphFormat.RightIndent = (right * 28.3465)
                style.ParagraphFormat.SpaceBefore = before
                style.ParagraphFormat.SpaceAfter = after
                style.ParagraphFormat.LineSpacingRule = 0
        doc.Repaginate()
        update_toc()
        tab_toc_numbers(doc)
        doc.Repaginate()
        for toc in doc.TablesOfContents:
            toc.UpdatePageNumbers()      # keeps the tabs put in by tab_toc_numbers
        doc.Save()
        doc.ExportAsFixedFormat(str(pdf), 17)
        doc.Close(SaveChanges=0)
        doc = None
    finally:
        for closer in (lambda: doc.Close(SaveChanges=0) if doc is not None else None,
                       lambda: word.Quit() if word is not None else None):
            try:
                closer()
            except Exception:
                pass
    shutil.copy2(tmp, docx_path)
    tmp.unlink()

    # Put the original (vector) cover pages in front of the exported PDF.
    out = fitz.open(str(pdf))
    out.delete_pages(0, 1)
    cover = fitz.open(str(COVER_DIR / "bia_2_trang.pdf"))
    out.insert_pdf(cover, from_page=1, to_page=1, start_at=0)
    make_cover(out)
    tmp_pdf = pdf.with_name(pdf.stem + "_tmp.pdf")
    out.save(str(tmp_pdf), garbage=3, deflate=True)
    out.close()
    shutil.move(str(tmp_pdf), str(pdf))
    print(f"exported {pdf} ({pdf.stat().st_size:,} bytes)")
    return pdf


FONTS = Path("C:/Windows/Fonts")
COVER_LINES = {
    "ministry": "BỘ KHOA HỌC VÀ CÔNG NGHỆ",
    "institute": "HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG",
    "faculty": "KHOA CÔNG NGHỆ THÔNG TIN 1",
    "kind": "ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC",
    "title": ["ĐỀ TÀI: HỆ THỐNG QUẢN LÝ TRI THỨC DOANH NGHIỆP",
              "VÀ XỬ LÝ YÊU CẦU NGHIỆP VỤ ỨNG DỤNG RAG VÀ AI TẠO SINH"],
    "supervisor": ("Giảng viên hướng dẫn: ", "PGS.TS Trần Đình Quế"),
    "students": [("Nguyễn Quý Thọ", "B22DCCN836"), ("Nguyễn Xuân Đạt", "B22DCCN200"),
                 ("Hoàng Lê Đức", "B22DCCN224")],
    "years": ("Niên khóa: ", "2022 - 2027"),
    "system": ("Hệ: ", "Đại học chính quy"),
    "place": "HÀ NỘI - 2026",
}


def make_cover(out) -> None:
    """First page of `out`: the cover in the layout of the group's mobile-app report
    (ornamental frame, logo, centred lines), with the thesis's own text in Times New
    Roman. Frame and logo: assets/cover/khung_mad.jpg, logo_ptit.png."""
    import fitz

    w, h = 595.92, 842.88
    page = out.new_page(pno=0, width=w, height=h)
    fw, fh = 546.0, 754.0                                   # frame size in the source report
    page.insert_image(fitz.Rect((w - fw) / 2, (h - fh) / 2, (w + fw) / 2, (h + fh) / 2),
                      filename=str(COVER_DIR / "khung_mad.jpg"))
    lw = 106.0                                              # logo width; height from its aspect
    lh = lw * 1525 / 1200
    page.insert_image(fitz.Rect((w - lw) / 2, 162, (w + lw) / 2, 162 + lh),
                      filename=str(COVER_DIR / "logo_ptit.png"))
    faces = {"r": FONTS / "times.ttf", "b": FONTS / "timesbd.ttf"}
    metrics = {k: fitz.Font(fontfile=str(v)) for k, v in faces.items()}
    for k, v in faces.items():
        page.insert_font(fontname="tnr" + k, fontfile=str(v))

    def width(text, face, size):
        return metrics[face].text_length(text, fontsize=size)

    def centred(y, parts, size):
        """parts: [(text, face)] written one after another, the whole line centred."""
        x = (w - sum(width(t, f, size) for t, f in parts)) / 2
        for text, face in parts:
            page.insert_text((x, y), text, fontname="tnr" + face, fontsize=size)
            x += width(text, face, size)

    L = COVER_LINES
    centred(90, [(L["ministry"], "r")], 13)
    centred(113, [(L["institute"], "b")], 14)
    centred(136, [(L["faculty"], "b")], 14)
    page.draw_line((w / 2 - 55, 149), (w / 2 + 55, 149), color=(0, 0, 0), width=0.6, dashes="[3 2] 0")
    centred(338, [(L["kind"], "b")], 24)
    size = 15
    while max(width(t, "b", size) for t in L["title"]) > 440:
        size -= 0.5
    for i, line in enumerate(L["title"]):
        centred(380 + i * 23, [(line, "b")], size)
    y = 470
    centred(y, [(L["supervisor"][0], "b"), (L["supervisor"][1], "r")], 13)
    centred(y + 34, [("Sinh viên thực hiện:", "b")], 13)
    names = L["students"]
    col = max(width(n, "r", 13) for n, _ in names) + 40
    block = col + max(width(c, "r", 13) for _, c in names)
    x0 = (w - block) / 2
    for i, (name, code) in enumerate(names):
        yy = y + 66 + i * 30
        page.insert_text((x0, yy), name, fontname="tnrr", fontsize=13)
        page.insert_text((x0 + col, yy), code, fontname="tnrr", fontsize=13)
    yy = y + 66 + len(names) * 30 + 8
    centred(yy, [(L["years"][0], "b"), (L["years"][1], "r")], 13)
    centred(yy + 34, [(L["system"][0], "b"), (L["system"][1], "r")], 13)
    centred(772, [(L["place"], "b")], 13)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--no-code-images", action="store_true", help="reuse images already in assets/code; render only the missing ones")
    parser.add_argument("--source", default=SOURCE_MD.name, help="Markdown source, e.g. in_chuong_2_5.md")
    parser.add_argument("--out", default=OUT_DOCX.stem, help="output stem, e.g. DO_AN_IN_CHUONG_2_5")
    parser.add_argument("--compact", action="store_true",
                        help="turn diagrams whose text prints under 4 pt upright, 12 pt tables kept on one page; keep Neo4j graphs upright")
    args = parser.parse_args()
    if args.compact:
        global ROTATE_GAIN, ROTATE_GRAPHS, COMPACT_GRAPH_H, TABLE_PT, TABLE_KEEP_WHOLE, CODE_DIR, ROT_DIR, ROTATE_BELOW_PT
        # Own image folders, so the full edition's code and turned figures stay as they are.
        CODE_DIR, ROT_DIR = BASE / "assets" / "code_rut_gon", BASE / "assets" / "rot_rut_gon"
        # Every table stays on one page with its caption, as in the full edition.
        ROTATE_GAIN, ROTATE_GRAPHS, COMPACT_GRAPH_H, TABLE_PT, TABLE_KEEP_WHOLE = 1.3, False, 12.5, 12, True
        ROTATE_BELOW_PT = 4.0       # text under 4 pt upright: turn the diagram (if >= 30 % larger)
    source_md = BASE / args.source
    out_docx = BASE / f"{args.out}.docx"
    out_md = BASE / f"{args.out}.md"

    clean = clean_body(bd.read_body(source_md))

    # Front matter (cover text) of the Markdown copy comes from the first print edition.
    old = (out_md if out_md.exists() else OUT_MD).read_text(encoding="utf-8")
    m = re.search(r"^# (MỤC LỤC|MỞ ĐẦU|CHƯƠNG \d+\.)", old, flags=re.M)
    out_md.write_text(old[: m.start()] + clean, encoding="utf-8")

    body = move_table_captions_below(clean)
    body = rci.render(body, CODE_DIR, reuse=args.no_code_images)
    figures, tables = collect_captions(body)
    body = rotate_wide_figures(body)
    body = soft_break_identifiers(body)
    FormDocx(source_md, figures, tables).build(body, out_docx)
    fix_symbol_fonts(out_docx)
    print(f"wrote {out_docx} ({out_docx.stat().st_size:,} bytes); {len(figures)} hình, {len(tables)} bảng")
    if args.pdf:
        pdf = export_pdf(out_docx)
        images = [(BASE / m).resolve() for m in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", body)]
        restore_full_resolution(pdf, images)


if __name__ == "__main__":
    main()
