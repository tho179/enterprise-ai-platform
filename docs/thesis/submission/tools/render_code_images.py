"""Render fenced code blocks as screenshots of the tool they belong to.

python / json -> VS Code (Light+ theme, easier to read on paper), commands -> VS Code PowerShell terminal,
cypher -> the editor of the Neo4j Browser running on localhost:7474.
No notebook is used anywhere in the project, so no Jupyter-style cell is produced.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

from playwright.sync_api import sync_playwright
from pygments import lex
from pygments.lexers import JavaLexer, JsonLexer, PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, Punctuation, String

PX_TO_CM = 0.0226  # 14px editor font prints at about 9pt
SCALE = 3  # device pixels per CSS pixel; 3 gives ~340 dpi in print
CHAR_W = 7.7
FENCE = re.compile(r"^```(\w*)\n(.*?)^```[ \t]*$", re.S | re.M)

FILES = [  # (first-line marker, tab name, breadcrumb path)
    ("model = SentenceTransformer", "benchmark_embeddings.py", "ai-service › scripts"),
    ("def embed_query", "embedding_service.py", "ai-service › app"),
    ("def rerank(", "reranker_service.py", "ai-service › app"),
    ("def document_id", "ids.py", "ai-service › app › knowledge_graph"),
    ("def build_pdf_record", "extract.py", "ai-service › app › knowledge_graph"),
    ("def load_pdf", "pipeline.py", "ai-service › app › knowledge_graph"),
    ("def fetch_html", "extract.py", "ai-service › app › knowledge_graph"),
    ("def load_links", "pipeline.py", "ai-service › app › knowledge_graph"),
    ("def merge(", "pipeline.py", "ai-service › app › knowledge_graph"),
    ("def plan_update", "pipeline.py", "ai-service › app › knowledge_graph"),
    ("vector_hits", "rag_service.py", "ai-service › app"),
    ("if vector_hits", "rag_service.py", "ai-service › app"),
]
JSON_NAMES = ["request.json", "response.json", "refusal.json"]

FLOW = {"if", "elif", "else", "for", "while", "return", "import", "from", "try", "except", "finally",
        "with", "as", "raise", "yield", "pass", "break", "continue", "assert", "del", "await"}
DECL = {"def", "class", "lambda", "global", "nonlocal", "async", "and", "or", "not", "in", "is",
        "True", "False", "None", "self"}
TYPES = {"str", "int", "float", "bool", "list", "dict", "set", "tuple", "bytes", "object", "Exception"}


def py_color(ttype, val, nxt):
    if ttype in Comment:
        return "#6a9955"
    if ttype in String:
        return "#ce9178"
    if ttype in Number:
        return "#b5cea8"
    if val in FLOW:
        return "#c586c0"
    if val in DECL:
        return "#569cd6"
    if ttype in Name.Function:
        return "#dcdcaa"
    if ttype in Name.Class:
        return "#4ec9b0"
    if ttype in Name.Builtin:
        return "#4ec9b0" if val in TYPES else "#dcdcaa"
    if ttype in Name:
        if nxt == "(":
            return "#4ec9b0" if val[:1].isupper() else "#dcdcaa"
        if val.isupper() and len(val) > 1:
            return "#4fc1ff"
        if val[:1].isupper():
            return "#4ec9b0"
        return "#9cdcfe"
    return "#d4d4d4"


def json_color(ttype, val, nxt):
    if ttype in String:
        return "#9cdcfe" if nxt == ":" else "#ce9178"
    if ttype in Number:
        return "#b5cea8"
    if val in ("true", "false", "null"):
        return "#569cd6"
    return "#d4d4d4"


def colorize(code: str, lexer, color_fn) -> list[str]:
    toks = [(t, v) for t, v in lex(code, lexer)]
    lines, cur = [], ""
    for i, (t, v) in enumerate(toks):
        nxt = next((x[1].strip() for x in toks[i + 1:] if x[1].strip()), "")
        color = color_fn(t, v, nxt[:1] if v.strip().isidentifier() or t in String else nxt)
        parts = v.split("\n")
        for j, part in enumerate(parts):
            if j:
                lines.append(cur); cur = ""
            if part:
                cur += f'<span style="color:{color}">{html.escape(part)}</span>'
    lines.append(cur)
    while lines and not re.sub("<[^>]+>", "", lines[-1]).strip():
        lines.pop()
    return lines


CSS = """
body{margin:0;background:#fff}
.win{display:inline-block;background:#1e1e1e;font-family:'Segoe UI',Arial,sans-serif;color:#ccc}
.tabs{background:#252526;height:35px;display:flex}
.tab{background:#1e1e1e;padding:0 16px;display:flex;align-items:center;gap:8px;font-size:13px;color:#fff;border-top:1px solid #0078d4}
.crumb{padding:3px 20px;font-size:12px;color:#a9a9a9;background:#1e1e1e;white-space:nowrap;overflow:hidden}
.chev{display:inline-block;width:14px;margin-left:-16px;margin-right:2px;color:#c5c5c5}
.fold{background:#3a3d41;color:#c5c5c5;border-radius:3px;padding:0 4px}
pre{margin:0;padding:8px 20px 14px 0;font-family:Consolas,'Courier New',monospace;font-size:14px;line-height:19px}
.ln{display:inline-block;width:46px;text-align:right;color:#858585;margin-right:22px;user-select:none}
.panel{display:flex;gap:22px;padding:7px 20px 6px;font-size:11px;color:#e7e7e7;background:#1e1e1e;border-bottom:1px solid #333}
.panel .on{border-bottom:1px solid #e7e7e7;padding-bottom:4px}.panel .off{color:#999}
.term{padding:10px 20px 14px;font-family:Consolas,'Courier New',monospace;font-size:14px;line-height:19px;white-space:pre-wrap;word-break:break-all;color:#ccc}
"""

ICON_PY = '<svg width="15" height="15" viewBox="0 0 16 16"><path d="M8 1c-3 0-3 1.3-3 2.2V5h3.1v.6H3.8C2.4 5.6 1.5 6.6 1.5 8.3s.8 2.7 2.2 2.7H5V9.5C5 8.5 5.8 7.7 6.8 7.7h3c.9 0 1.5-.7 1.5-1.6V3.2C11.3 2 10 1 8 1z" fill="#3a7ebb"/><path d="M8 15c3 0 3-1.3 3-2.2V11H7.9v-.6h4.3c1.4 0 2.3-1 2.3-2.7S13.700 5 12.300 5H11v1.500c0 1-.8 1.800-1.800 1.800h-3c-.9 0-1.500.7-1.500 1.600v2.900C4.700 14 6 15 8 15z" fill="#fdd835"/></svg>'
ICON_JSON = '<span style="color:#cbcb41;font-size:12px;font-weight:bold">{}</span>'


def vscode_editor(code, name, crumb, lexer, color_fn):
    lines = colorize(code.rstrip("\n"), lexer, color_fn)
    chars = max(len(re.sub("<[^>]+>", "", html.unescape(x))) for x in lines)
    width = max(520, int(46 + 22 + chars * CHAR_W + 40))
    body = "\n".join(f'<span class="ln">{i}</span>{ln}' for i, ln in enumerate(lines, 1))
    icon = ICON_PY if name.endswith(".py") else ICON_JSON
    crumb_html = f'<div class="crumb">{html.escape(crumb)} › {html.escape(name)}</div>' if crumb else ""
    page = (f"<style>{CSS}</style><div class='win' style='width:{width}px'><div class='tabs'>"
            f"<div class='tab'>{icon}{html.escape(name)}</div></div>{crumb_html}<pre>{body}</pre></div>")
    return page, width


# --- "src" blocks: real lines of a repository file, with their real line numbers -----
# A fenced block of language "src" holds "path:first-last", optionally followed by
# "fold a-b": line a stays visible with VS Code's fold marker and lines a+1..b are
# hidden, as when that region is folded in the editor. An optional "| text" at the
# end is a guard: line `first` must contain that text, so a file that has moved
# under the range stops the build instead of printing the wrong lines.
ROOT = Path(__file__).resolve().parents[4]
SRC_SPEC = re.compile(r"^\s*([\w./\-]+):(\d+)-(\d+)((?:\s+fold\s+\d+-\d+)*)\s*(?:\|\s*(.+?))?\s*$")
JAVA_FLOW = {"if", "else", "for", "while", "do", "return", "try", "catch", "finally", "throw",
             "switch", "case", "break", "continue", "yield"}
CYPHER_KW = {"MATCH", "OPTIONAL", "WHERE", "AND", "OR", "XOR", "NOT", "IN", "IS", "NULL", "RETURN",
             "WITH", "AS", "ORDER", "BY", "LIMIT", "SKIP", "UNWIND", "MERGE", "SET", "CREATE", "DELETE",
             "DETACH", "REMOVE", "DISTINCT", "CASE", "WHEN", "THEN", "ELSE", "END", "EXISTS", "ON",
             "STARTS", "ENDS", "CONTAINS", "DESC", "ASC", "CALL", "YIELD", "UNION", "TRUE", "FALSE"}
CYPHER_TOKEN = re.compile(r"//.*|'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|\$\w+|\d+(?:\.\d+)?|\w+|\s+|.")
ICON_JAVA = '<span style="color:#cc3e44;font-size:12px;font-weight:bold">J</span>'
ICON_FILE = '<span style="color:#7e8b97;font-size:13px">&#9776;</span>'


def java_color(ttype, val, nxt):
    if ttype in Comment:
        return "#6a9955"
    if ttype in String:
        return "#ce9178"
    if ttype in Number:
        return "#b5cea8"
    if ttype in Keyword:
        return "#c586c0" if val in JAVA_FLOW else "#569cd6"
    if ttype in Name.Decorator:
        return "#dcdcaa"
    if ttype in Name:
        if nxt == "(":
            return "#4ec9b0" if val[:1].isupper() and not val.isupper() else "#dcdcaa"
        if val.isupper() and len(val) > 1:
            return "#4fc1ff"
        if val[:1].isupper():
            return "#4ec9b0"
        return "#9cdcfe"
    return "#d4d4d4"


def cypher_line(line: str) -> str:
    toks = CYPHER_TOKEN.findall(line)
    out = []
    for i, tok in enumerate(toks):
        prev = toks[i - 1] if i else ""
        nxt = next((t for t in toks[i + 1:] if t.strip()), "")
        if tok.startswith("//"):
            color = "#6a9955"
        elif tok[:1] in "'\"":
            color = "#ce9178"
        elif tok.startswith("$"):
            color = "#4fc1ff"
        elif tok[:1].isdigit():
            color = "#b5cea8"
        elif re.fullmatch(r"\w+", tok):
            if tok.upper() in CYPHER_KW and (tok.isupper() or tok in ("true", "false")):
                color = "#569cd6"
            elif prev == ":":            # (n:Label), [:TYPE]
                color = "#4ec9b0"
            elif nxt == "(":
                color = "#dcdcaa"
            else:
                color = "#9cdcfe"
        else:
            color = "#d4d4d4"
        out.append(f'<span style="color:{color}">{html.escape(tok)}</span>' if tok.strip() else tok)
    return "".join(out)


def source_lines(path: str, first: int, last: int) -> list[str]:
    text = (ROOT / path).read_text(encoding="utf-8").splitlines()
    assert 1 <= first <= last <= len(text), (path, first, last, len(text))
    lines = text[first - 1:last]
    if path.endswith(".cypher"):
        return [cypher_line(x) for x in lines]
    lexer = JavaLexer() if path.endswith(".java") else PythonLexer()
    colored = colorize("\n".join(lines) + "\n", lexer, java_color if path.endswith(".java") else py_color)
    colored += [""] * (len(lines) - len(colored))     # trailing blank lines were dropped
    return colored


def source_editor(spec: str):
    m = SRC_SPEC.match(spec)
    assert m, f"bad src block: {spec!r}"
    path, first, last = m.group(1), int(m.group(2)), int(m.group(3))
    folds = {int(a): int(b) for a, b in re.findall(r"(\d+)-(\d+)", m.group(4) or "")}
    expect = m.group(5)
    actual = (ROOT / path).read_text(encoding="utf-8").splitlines()[first - 1]
    assert not expect or expect in actual, (
        f"{path}:{first} no longer starts the range: expected {expect!r}, found {actual.strip()!r}")
    lines = source_lines(path, first, last)
    rows, n, chars = [], first, 0
    while n <= last:
        ln = lines[n - first]
        fold = folds.get(n)
        gutter = '<span class="chev">&#8250;</span>' if fold else '<span class="chev"></span>'
        tail = ' <span class="fold">&#8943;</span>' if fold else ""
        rows.append(f'<span class="ln">{n}</span>{gutter}{ln}{tail}')
        chars = max(chars, len(html.unescape(re.sub("<[^>]+>", "", ln))) + (3 if fold else 0))
        n = fold + 1 if fold else n + 1
    name = path.rsplit("/", 1)[-1]
    crumb = " › ".join(path.split("/")[:-1])
    icon = ICON_PY if name.endswith(".py") else ICON_JAVA if name.endswith(".java") else ICON_FILE
    width = max(520, int(46 + 30 + chars * CHAR_W + 40))
    page = (f"<style>{CSS}</style><div class='win' style='width:{width}px'><div class='tabs'>"
            f"<div class='tab'>{icon}{html.escape(name)}</div></div>"
            f"<div class='crumb'>{html.escape(crumb)} › {html.escape(name)}</div>"
            f"<pre>{chr(10).join(rows)}</pre></div>")
    return page, width


def terminal(code: str):
    out = []
    for line in code.rstrip("\n").splitlines():
        ps = re.match(r"(PS [^>]*>) (\S+)(.*)$", line)
        if ps:   # "PS C:\dir> command args": prompt, command in yellow, flags in grey
            row = f'<span style="color:#ccc">{html.escape(ps.group(1))} </span>'
            row += f'<span style="color:#e5e510">{html.escape(ps.group(2))}</span>'
            for t in ps.group(3).split():
                col = "#9a9a9a" if t.startswith("-") else "#ccc"
                row += f' <span style="color:{col}">{html.escape(t)}</span>'
            out.append(row)
        elif line.startswith("python "):
            toks = line.split(" ")
            row = '<span style="color:#ccc">PS C:\\enterprise-ai-platform\\ai-service&gt; </span>'
            row += f'<span style="color:#e5e510">{html.escape(toks[0])}</span>'
            for t in toks[1:]:
                col = "#9a9a9a" if t.startswith("-") else "#ccc"
                row += f' <span style="color:{col}">{html.escape(t)}</span>'
            out.append(row)
        else:
            out.append(html.escape(line))
    chars = min(100, max(len(re.sub("<[^>]+>", "", html.unescape(x))) for x in out))
    width = max(520, int(chars * CHAR_W + 90))   # padding, and wider fallback glyphs for Vietnamese
    page = (f"<style>{CSS}</style><div class='win' style='width:{width}px'><div class='panel'>"
            "<span class='off'>PROBLEMS</span><span class='off'>OUTPUT</span><span class='off'>DEBUG CONSOLE</span>"
            "<span class='on'>TERMINAL</span><span class='off'>PORTS</span></div>"
            f"<div class='term'>{chr(10).join(out)}</div></div>")
    return page, width


def pick_python_file(code: str):
    first = code.lstrip().splitlines()[0]
    for marker, name, crumb in FILES:
        if marker in first or (marker in code[:200] and marker.startswith("vector_hits")):
            return name, crumb
    return "module.py", "ai-service › app"


def render(body: str, outdir: Path, reuse: bool = False) -> str:
    outdir.mkdir(parents=True, exist_ok=True)
    # the image tags point at the folder the images are written to (assets/code or
    # assets/code_rut_gon), relative to the submission folder the builder resolves from
    rel = f"assets/{outdir.name}"
    jobs, counter = [], {"n": 0, "json": 0}

    def repl(m):
        lang, code = m.group(1), m.group(2)
        if lang == "src":   # real repository lines; always re-rendered, the file may have changed
            spec = code.strip()
            path, rng = spec.split()[0].rsplit(":", 1)
            png = outdir / f"src_{Path(path).stem}_{rng.replace('-', '_')}.png"
            jobs.append(("src", spec, png))
            return f"![code]({rel}/{png.name})"
        if lang not in ("python", "json", "cypher", "shell") and not (
                lang == "text" and all(l.startswith("python ") or not l.strip() or l.startswith(("Ran ", "OK", "-----"))
                                       for l in code.splitlines())):
            return m.group(0)
        counter["n"] += 1
        n = counter["n"]
        pieces = [code]
        if lang == "python" and "def build_pdf_record" in code and "def load_pdf" in code:
            head, tail = code.split("def load_pdf", 1)
            pieces = [head.rstrip() + "\n", "def load_pdf" + tail]
        tags = []
        for k, piece in enumerate(pieces):
            png = outdir / f"code{n:02d}{'abc'[k] if len(pieces) > 1 else ''}.png"
            jobs.append((lang, piece, png))
            tags.append(f"![code]({rel}/{png.name})")
        return "\n\n".join(tags)

    new_body = FENCE.sub(repl, body)
    widths = {}
    if reuse:   # keep the images already there; render only the missing ones
        for _, _, png in jobs:
            if png.exists():
                widths[png.name] = image_width(png)
        jobs = [job for job in jobs if job[0] == "src" or not job[2].exists()]
    if not jobs:
        for name, w in widths.items():
            new_body = new_body.replace(f"![code]({rel}/{name})", f"![code|{w}]({rel}/{name})")
        return new_body
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        pg = b.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=SCALE)
        neo = None
        for lang, code, png in jobs:
            if lang == "src":
                page, w = source_editor(code)
            elif lang == "python":
                name, crumb = pick_python_file(code)
                page, w = vscode_editor(code, name, crumb, PythonLexer(), py_color)
            elif lang == "json":
                name = JSON_NAMES[counter["json"] % 3]; counter["json"] += 1
                page, w = vscode_editor(code, name, "", JsonLexer(), json_color)
            elif lang in ("text", "shell"):     # shell: commands shown in a terminal
                page, w = terminal(code)
            else:
                if neo is None:
                    neo = b.new_page(viewport={"width": 1500, "height": 950}, device_scale_factor=SCALE)
                    neo.goto("http://localhost:7474/browser/", wait_until="domcontentloaded")
                    neo.wait_for_selector("input[type=password]")
                    neo.fill("input[type=password]", "eakwp-neo4j"); neo.press("input[type=password]", "Enter")
                    neo.wait_for_timeout(4000)
                    if neo.locator("text=Dismiss").count():
                        neo.locator("text=Dismiss").first.click()
                    # the editor's lint markers and bracket matching are not part of the code
                    neo.add_style_tag(content=".cm-lintPoint:after,.cm-lint-marker{display:none!important}"
                                      ".cm-lintRange{background:none!important}"
                                      ".cm-matchingBracket,.cm-nonmatchingBracket{background:none!important;"
                                      "outline:none!important}")
                ed = neo.locator(".cm-content").first
                ed.click(); neo.keyboard.press("Control+A"); neo.keyboard.press("Delete")
                neo.keyboard.insert_text(code.rstrip("\n")); neo.keyboard.press("Escape")
                neo.wait_for_timeout(700)
                neo.locator(".cm-editor").first.screenshot(path=str(png))
                trim_right(png)
                widths[png.name] = image_width(png)
                continue
            pg.set_content(to_light(page))
            pg.locator(".win").screenshot(path=str(png))
            widths[png.name] = w
        b.close()
    for name, w in widths.items():
        new_body = new_body.replace(f"![code]({rel}/{name})", f"![code|{w}]({rel}/{name})")
    return new_body


# The colours above are VS Code's Dark+ theme; the printed thesis uses Light+ (white
# editor), so every colour of a page is swapped for its Light+ counterpart.
LIGHT = {
    "#1e1e1e": "#ffffff", "#252526": "#f3f3f3", "#333": "#e5e5e5", "#3a3d41": "#e4e6f1",
    "#6a9955": "#008000", "#ce9178": "#a31515", "#b5cea8": "#098658", "#c586c0": "#af00db",
    "#569cd6": "#0000ff", "#dcdcaa": "#795e26", "#4ec9b0": "#267f99", "#4fc1ff": "#0070c1",
    "#9cdcfe": "#001080", "#d4d4d4": "#000000", "#858585": "#237893", "#a9a9a9": "#616161",
    "#c5c5c5": "#424242", "#e7e7e7": "#424242", "#e5e510": "#795e26", "#9a9a9a": "#6e6e6e",
    "#ccc": "#333333", "#fff": "#333333", "#999": "#717171",
}
LIGHT_RE = re.compile("|".join(sorted(map(re.escape, LIGHT), key=len, reverse=True)) + r"(?![0-9a-fA-F])")


def to_light(page: str) -> str:
    css_end = page.index("</style>")
    head = page[:css_end].replace("body{margin:0;background:#fff}", "body{margin:0;background:#ffffff}")
    head = head.replace(".win{display:inline-block;", ".win{display:inline-block;border:1px solid #c8c8c8;")
    return LIGHT_RE.sub(lambda m: LIGHT[m.group(0)], head) + LIGHT_RE.sub(lambda m: LIGHT[m.group(0)], page[css_end:])


def image_width(png: Path) -> int:
    from PIL import Image
    return Image.open(png).width // SCALE


def trim_right(png: Path, pad=18 * SCALE // 1):
    from PIL import Image, ImageChops
    im = Image.open(png).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    right = min(im.width, (box[2] + pad * 2) if box else im.width)
    im.crop((0, 0, right, im.height)).save(png, optimize=True)
