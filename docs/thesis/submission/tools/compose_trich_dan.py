"""Hình 'từ trang PDF đến trích dẫn': three real images side by side, nothing drawn on them.

(a) page 21 of Dieu_le_cong_ty_2021.pdf (a scan; same file as upload 84202bc4, file_hash f2a6ee82…),
(c) its Chunk node in Neo4j Browser (tools/neo4j_capture/capture_kb_v3.cjs neo4j_doan_trich_dan),
(b) citation 1 of the answer in assets/ui/07_hoi_dap_trich_dan.png (Hình 6.4).
    python tools/compose_trich_dan.py assets/neo4j/neo4j_doan_trich_dan.png
"""
import sys
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[2]
PDF = ROOT / "ai-service/data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2021.pdf"
OUT = BASE / "assets/du_lieu/trang_doan_trich_dan.png"
W = 2400   # composite width, px
FONT = ImageFont.truetype("C:/Windows/Fonts/times.ttf", 40)


def page_crop():
    page = fitz.open(PDF)[20]                                  # page 21
    clip = fitz.Rect(40, 432, 560, 590)                        # "CHƯƠNG VII" to the end of khoản 1
    pix = page.get_pixmap(dpi=220, clip=clip)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def card_crop():
    im = Image.open(BASE / "assets/ui/07_hoi_dap_trich_dan.png").convert("RGB")
    return im.crop((1336, 192, 1712, 372))                     # citation 1


def fit(im, width):
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def labelled(im, text):
    pad = 56
    out = Image.new("RGB", (im.width, im.height + pad), "white")
    out.paste(im, (0, 0))
    ImageDraw.Draw(out).text((im.width // 2, im.height + 8), text, fill="black", font=FONT, anchor="ma")
    return out


def border(im):
    ImageDraw.Draw(im).rectangle((0, 0, im.width - 1, im.height - 1), outline=(160, 160, 160), width=2)
    return im


def main(neo_png):
    gap = 40
    a = labelled(border(fit(page_crop(), 1420)), "(a) Trang 21 của tệp PDF (bản quét)")
    c = labelled(border(fit(card_crop(), W - 1420 - gap)), "(b) Trích dẫn số 1 trong câu trả lời")
    b = labelled(border(fit(Image.open(neo_png).convert("RGB"), W)), "(c) Đoạn được trích dẫn: nút Chunk trong Neo4j")
    top_h = max(a.height, c.height)
    out = Image.new("RGB", (W, top_h + gap + b.height), "white")
    out.paste(a, (0, 0))
    out.paste(c, (1420 + gap, (top_h - c.height) // 2))
    out.paste(b, (0, top_h + gap))
    out.save(OUT, optimize=True)
    print(OUT, out.size)


if __name__ == "__main__":
    main(sys.argv[1])
