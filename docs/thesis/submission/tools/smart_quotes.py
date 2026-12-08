"""Straight quotes in the running text become the curly quotes Word types: “ ” and ‘ ’.

Left alone: fenced code blocks, inline `code`, $math$ ($h'$ is a prime), URLs, image
and source-figure lines. A quote after a space, the line start or an opening bracket
opens; any other closes. An apostrophe inside a word (O'Reilly) becomes ’.
    python tools/smart_quotes.py rut_gon/*.md
"""
import re
import sys

KEEP = re.compile(r"(`[^`]*`|\$\$.*?\$\$|\$[^$]*\$|https?://\S+|<[^>]+>)")
OPENERS = " \t([{–—/“‘"


def curl(text: str) -> str:
    out = []
    for i, ch in enumerate(text):
        prev = text[i - 1] if i else " "
        nxt = text[i + 1] if i + 1 < len(text) else " "
        if ch == '"':
            out.append("“" if prev in OPENERS else "”")
        elif ch == "'":
            if prev.isalnum() and nxt.isalnum():
                out.append("’")                      # O'Reilly
            else:
                out.append("‘" if prev in OPENERS else "’")
        else:
            out.append(ch)
    return "".join(out)


def convert_line(line: str) -> str:
    if line.startswith(("![", "<!--")):
        return line
    parts = KEEP.split(line)
    return "".join(p if KEEP.fullmatch(p) else curl(p) for p in parts)


def convert(text: str) -> str:
    lines, fenced = text.split("\n"), False
    for k, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            lines[k] = convert_line(line)
    return "\n".join(lines)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            old = f.read()
        new = convert(old)
        if new != old:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
        print(f"{path}: {sum(a != b for a, b in zip(old, new))} quotes")
