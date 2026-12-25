import io
import logging
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Optional
import pymupdf

try:
    # pyrefly: ignore [missing-import]
    import pytesseract
    # pyrefly: ignore [missing-import]
    from PIL import Image
    import shutil
    import os
    
    # [TỰ ĐỘNG FIX LỖI TESSERACT TRÊN WINDOWS]
    # Nếu tesseract chưa có trong PATH (chưa khởi động lại Terminal), thử tìm trực tiếp ở C:\Program Files
    if os.name == 'nt' and not shutil.which("tesseract"):
        tess_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.exists(tess_path):
            pytesseract.pytesseract.tesseract_cmd = tess_path
            
    HAS_OCR = True
except ImportError:
    pytesseract = None
    Image = None
    HAS_OCR = False

try:
    from app.config import settings
    from app.font_converter import TCVN3_TO_UNICODE, is_tcvn3_encoded, normalize_vietnamese_text
    from app.ocr_correction import correct_text, correct_words
    from app.accent_restore import restore_text, restore_words
    from app.ocr_cleanup import clean_words, group_lines, lines_to_text
except ImportError:
    from config import settings
    from font_converter import TCVN3_TO_UNICODE, is_tcvn3_encoded, normalize_vietnamese_text
    from ocr_correction import correct_text, correct_words
    from accent_restore import restore_text, restore_words
    from ocr_cleanup import clean_words, group_lines, lines_to_text

logger = logging.getLogger(__name__)


_INSTALLED_LANGS: Optional[set] = None


def ocr_lang() -> str:
    """OCR_LANG limited to the Tesseract languages installed: a missing one would fail every page."""
    global _INSTALLED_LANGS
    if _INSTALLED_LANGS is None:
        try:
            _INSTALLED_LANGS = set(pytesseract.get_languages(config=""))
        except Exception:
            _INSTALLED_LANGS = set()
    wanted = [lang for lang in settings.OCR_LANG.split("+") if lang]
    usable = [lang for lang in wanted if not _INSTALLED_LANGS or lang in _INSTALLED_LANGS]
    return "+".join(usable) or "vie"


def ocr_page(page, dpi: int = 300, lang: Optional[str] = None) -> dict:
    """
    Thực hiện OCR trên đối tượng Trang của PyMuPDF không cần dùng thư viện pdf2image.
    Kết xuất trang thành ảnh PNG trong bộ nhớ, sau đó chạy Tesseract OCR.
    Trả về dictionary gồm 'text' (đoạn văn bản tổng) và 'words' (danh sách từng từ kèm tọa độ).
    """
    if not HAS_OCR or pytesseract is None or Image is None:
        logger.warning("pytesseract hoặc Pillow chưa được cài đặt. Bỏ qua OCR fallback.")
        return {"text": "", "words": [], "pixel_size": (0, 0)}

    try:
        pix = page.get_pixmap(dpi=dpi)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        
        # Lấy dữ liệu chi tiết kèm bounding box
        data = pytesseract.image_to_data(img, lang=lang or ocr_lang(), output_type=pytesseract.Output.DICT)
        
        words_data = []

        for i in range(len(data['text'])):
            conf = int(float(data['conf'][i]))
            word_text = data['text'][i].strip()

            if conf > -1 and word_text:
                # Ghi nhận thông tin từ, bounding box và dòng Tesseract chứa nó
                words_data.append({
                    "text": word_text,
                    "x": data['left'][i],
                    "y": data['top'][i],
                    "width": data['width'][i],
                    "height": data['height'][i],
                    "confidence": conf,
                    "line": (data['block_num'][i], data['par_num'][i], data['line_num'][i]),
                })

        # Bỏ dấu mộc, chữ ký, chữ viết tay và dòng chấm của mục lục (Tesseract đọc
        # chúng thành chuỗi ký hiệu độ tin cậy thấp), rồi tách ô của bảng.
        words_data, dropped = clean_words(words_data)
        if dropped:
            logger.info("OCR trang %s: bỏ %s từ không phải chữ in", page.number + 1, dropped)
        full_text = lines_to_text(group_lines(words_data, [word["line"] for word in words_data]))

        return {
            "text": full_text.strip(),
            "words": words_data,
            # Kích thước ảnh thật mà tọa độ words quy chiếu (pixel), khác hệ point của PDF
            "pixel_size": (pix.width, pix.height)
        }
    except Exception as e:
        logger.warning(f"Lỗi OCR cho trang {page.number + 1}: {e}")
        return {"text": "", "words": [], "pixel_size": (0, 0)}


# A scan signed digitally carries the signature as a line of text. That line alone
# used to make the page count as text, and the scanned page itself was never read.
SPARSE_PAGE_CHARS = 400
SCAN_COVER = 0.5  # share of the page its largest picture takes


def _is_scan_with_a_line(page, raw_text: str) -> bool:
    """Little text over a picture of the page: the words are in the picture."""
    if len(raw_text) >= SPARSE_PAGE_CHARS:
        return False
    area = abs(page.rect)
    return area > 0 and any(
        abs(pymupdf.Rect(image["bbox"]) & page.rect) / area >= SCAN_COVER for image in page.get_image_info()
    )


TABLE_FILLED = 0.8   # share of non-empty cells: lower is a form or a table of contents
MIN_TABLE_COLUMNS = 2


def _clean_rows(rows) -> list[list[str]]:
    rows = [[(cell or "").replace("\n", " ").strip() for cell in row] for row in rows]
    width = max((len(row) for row in rows), default=0)
    used = [i for i in range(width) if any(i < len(row) and row[i] for row in rows)]
    rows = [[row[i] if i < len(row) else "" for i in used] for row in rows]
    return [row for row in rows if any(row)]


def _data_tables(page) -> list[tuple]:
    """(box, rows) of the real data tables of a text page. A form or a table of
    contents is also drawn as cells but is mostly empty; it stays plain text."""
    try:
        found = page.find_tables().tables
    except Exception as exc:
        logger.debug("Không dò được bảng ở trang %s: %s", page.number + 1, exc)
        return []
    tables = []
    for table in found:
        rows = _clean_rows(table.extract())
        if len(rows) < 2 or len(rows[0]) < MIN_TABLE_COLUMNS:
            continue
        cells = sum(len(row) for row in rows)
        if sum(1 for row in rows for cell in row if cell) / cells >= TABLE_FILLED:
            tables.append((pymupdf.Rect(table.bbox), rows))
    return tables


def _text_with_tables(page, tables: list[tuple]) -> str:
    """Page text where each table is its rows ("Cột: giá trị; …") in the place of
    the table, instead of its cells one after another."""
    # Late: office_parser imports the knowledge graph, which imports this module.
    try:
        from app.office_parser import _table_rows
    except ImportError:
        from office_parser import _table_rows
    lines, placed = [], set()
    for x0, y0, x1, y1, block, _, kind in page.get_text("blocks", sort=True):
        if kind != 0:
            continue
        centre = pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)
        inside = next((i for i, (box, _) in enumerate(tables) if centre in box), None)
        if inside is None:
            lines.append(block.strip())
        elif inside not in placed:
            placed.add(inside)
            lines.extend(_table_rows(tables[inside][1]))
    return "\n".join(line for line in lines if line)


RUNNING_LINES_AT_EDGE = 3   # lines looked at from the top and from the bottom of a page
RUNNING_MIN_PAGES = 5       # a document shorter than this has no running header to find
RUNNING_SHARE = 0.5         # share of the pages a line must head or foot to be one
RUNNING_MAX_CHARS = 50
# Only a page number varies from page to page in a running line. Any other digits
# are text: "có hiệu lực kể từ ngày 01 tháng 7 năm 2026" is a clause, not a header.
_PAGE_NUMBER = re.compile(r"(?i)^\s*[-–]?\s*(?:(?:trang|page)\s*)?\d{1,4}(?:\s*(?:/|of|trên)\s*\d{1,4})?\s*[-–]?\s*$")


def _running_key(line: str) -> str:
    """"Trang 19/21" and "Trang 20/21" are one line; case and spacing do not matter."""
    folded = " ".join(line.casefold().split())
    return re.sub(r"\d+", "#", folded) if _PAGE_NUMBER.match(folded) else folded


RUNNING_SIMILAR = 0.75          # how alike two readings of one line must be
RUNNING_FUZZY_MIN_CHARS = 10    # shorter lines ("IV.", "10.") are compared exactly
RUNNING_PREFIX_SIMILAR = 0.80
RUNNING_READINGS = 12           # readings of one running line kept for the glued-line check


def _digits(text: str) -> list[str]:
    return re.findall(r"\d+", text)


def _alike(left: str, right: str) -> bool:
    """Two readings of one running line: the OCR drops, adds and swaps letters
    ("Nội bộ / ưernal se Only" for "Nội bộ / Use Only"), but never turns one number
    into another, so "Điều 5. Quyền" and "Điều 6. Nghĩa vụ" stay two headings."""
    if left == right:
        return True
    if min(len(left), len(right)) < RUNNING_FUZZY_MIN_CHARS or _digits(left) != _digits(right):
        return False
    if abs(len(left) - len(right)) > 0.4 * max(len(left), len(right)):
        return False
    matcher = SequenceMatcher(None, left, right, autojunk=False)
    return (
        matcher.real_quick_ratio() >= RUNNING_SIMILAR
        and matcher.quick_ratio() >= RUNNING_SIMILAR
        and matcher.ratio() >= RUNNING_SIMILAR
    )


def _running_prefix(line: str, representatives: list[str]) -> int:
    """Where a running line ends when OCR glued it to the text after it
    ("Nội bộ / ưernal Use Only Departnent: means that…"); 0 when it does not."""
    folded = " ".join(line.casefold().split())
    best, cut = 0.0, 0
    for rep in representatives:
        if len(rep) < RUNNING_FUZZY_MIN_CHARS:
            continue
        for end in range(max(len(rep) - 3, 1), min(len(rep) + 8, len(folded) - RUNNING_FUZZY_MIN_CHARS) + 1):
            ratio = SequenceMatcher(None, rep, folded[:end], autojunk=False).ratio()
            if ratio > best:
                best, cut = ratio, end
    if best < RUNNING_PREFIX_SIMILAR:
        return 0
    # `cut` counts characters of the whitespace-collapsed line: map it back.
    seen, index = 0, 0
    collapsed = False
    for index, char in enumerate(line):
        if seen >= cut:
            break
        if char.isspace():
            if not collapsed:
                seen += 1
            collapsed = True
        else:
            seen += 1
            collapsed = False
    else:
        index = len(line)
    return index


def strip_running_lines(pages: list[dict]) -> list[dict]:
    """Remove page headers and footers ("Nội bộ / Use Only", "Trang 19/21"): a line
    that opens or closes at least half of the pages, whichever way the OCR misread it,
    page number aside. They start chunks with words that say nothing and, repeated
    in every chunk, dilute what each one is about."""
    if len(pages) < RUNNING_MIN_PAGES:
        return pages
    edges = []
    for page in pages:
        lines = [line for line in page["text"].split("\n") if line.strip()]
        edge = set(lines[:RUNNING_LINES_AT_EDGE]) | set(lines[-RUNNING_LINES_AT_EDGE:])
        edges.append({_running_key(line) for line in edge if len(line.strip()) <= RUNNING_MAX_CHARS})
    counts: dict[str, int] = {}
    for keys in edges:
        for key in keys:
            counts[key] = counts.get(key, 0) + 1
    # One cluster per running line, whichever way it was read: the commonest
    # reading stands for the rest.
    clusters: list[list[str]] = []
    for key in sorted(counts, key=lambda k: (-counts[k], k)):
        for cluster in clusters:
            # Like any reading already in the cluster, not only the commonest one:
            # "…ưernal Use" is close to "…ưernal Use Only", not to "…Use Only".
            if any(_alike(member, key) for member in cluster):
                cluster.append(key)
                break
        else:
            clusters.append([key])
    needed = max(3, int(RUNNING_SHARE * len(pages) + 0.999))
    running: set[str] = set()
    representatives: list[str] = []
    for cluster in clusters:
        members = set(cluster)
        if len(cluster[0]) > 3 and sum(1 for keys in edges if keys & members) >= needed:
            running |= members
            # Every reading seen, commonest first: a glued line is compared with
            # the reading it is closest to.
            representatives.extend(cluster[:RUNNING_READINGS])
    if not running:
        return pages
    for page in pages:
        lines = page["text"].split("\n")
        filled = [i for i, line in enumerate(lines) if line.strip()]
        edge = filled[:RUNNING_LINES_AT_EDGE] + filled[-RUNNING_LINES_AT_EDGE:]
        drop = {i for i in edge if len(lines[i].strip()) <= RUNNING_MAX_CHARS and _running_key(lines[i]) in running}
        for i in set(edge) - drop:
            cut = _running_prefix(lines[i], representatives) if len(lines[i].strip()) > RUNNING_MAX_CHARS else 0
            if cut:
                lines[i] = lines[i][cut:].lstrip(" /|-:;.")
        if drop or any(lines[i] != line for i, line in enumerate(page["text"].split("\n"))):
            page["text"] = "\n".join(line for i, line in enumerate(lines) if i not in drop).strip()
    return [page for page in pages if page["text"]]


def _normalize_words(raw_words: list[dict], page_width: float, page_height: float) -> list[dict]:
    """
    Chuyển danh sách từ + bbox sang tọa độ tỷ lệ 0..1 so với trang,
    để phía viewer tô vàng không phụ thuộc độ phân giải render.
    """
    normalized = []
    for word in raw_words:
        text = word.get("text", "").strip()
        if not text:
            continue
        x, y = word.get("x", 0.0), word.get("y", 0.0)
        w, h = word.get("width", 0.0), word.get("height", 0.0)
        if page_width <= 0 or page_height <= 0 or w <= 0 or h <= 0:
            continue
        normalized.append({
            "text": text,
            "x": round(max(0.0, x / page_width), 5),
            "y": round(max(0.0, y / page_height), 5),
            "w": round(min(1.0, w / page_width), 5),
            "h": round(min(1.0, h / page_height), 5),
        })
    return normalized


def extract_text_from_pdf(file_path: str, min_text_len: int = 30, only_pages=None) -> list[dict]:
    """
    Trình phân tích PDF hỗn hợp (Hybrid PDF Parser):
    1. Cố gắng trích xuất lớp văn bản (Text Layer) thông qua PyMuPDF.
    2. Nếu không có lớp văn bản hoặc quá ngắn (PDF dạng Scan), chuyển sang dùng Tesseract OCR.
       Trang scan chỉ có dòng chữ ký số cũng vậy: lấy bản OCR khi nó dài hơn hẳn lớp văn bản.
    3. Chuẩn hóa các bảng mã phông chữ cũ (TCVN3 / VNI) chỉ dành riêng cho phần trích xuất từ lớp văn bản.

    only_pages: chỉ đọc (và OCR) các trang này, đánh số từ 1; None là mọi trang.
    Dùng khi mở một trích dẫn: OCR cả tài liệu scan 40 trang mất vài phút.

    Trả về:
        [{"page": 1, "text": "..."}, ...]
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File không tồn tại: {file_path}")

    pages = []

    with pymupdf.open(file_path) as document:
        for page_number, page in enumerate(document, start=1):
            if only_pages is not None and page_number not in only_pages:
                continue
            raw_text = page.get_text("text").strip()

            words_data = []
            rects = page.rect
            page_width, page_height = rects.width, rects.height
            ref_width, ref_height = page_width, page_height

            ocr_result = None
            if len(raw_text) < min_text_len:
                ocr_result = ocr_page(page)
            elif _is_scan_with_a_line(page, raw_text):
                scanned = ocr_page(page)
                if len(scanned["text"]) > 2 * len(raw_text):
                    ocr_result = scanned

            # 1. Nhánh xử lý lớp văn bản (Text Layer)
            if ocr_result is None:
                tables = _data_tables(page)
                text = normalize_vietnamese_text(_text_with_tables(page, tables) if tables else raw_text)
                source = "native"

                # One box per word, as OCR gives: document-service finds a passage
                # by comparing it word by word, so a box holding a whole line (a
                # PyMuPDF span) never matches and the passage was not highlighted.
                # A legacy TCVN3 page is recognised on its whole text: one word is
                # too short for is_tcvn3_encoded.
                legacy = is_tcvn3_encoded(raw_text)
                for x0, y0, x1, y1, word, *_ in page.get_text("words"):
                    word = word.strip()
                    if not word:
                        continue
                    if legacy:
                        word = "".join(TCVN3_TO_UNICODE.get(char, char) for char in word)
                    words_data.append({
                        "text": word,
                        "x": x0,
                        "y": y0,
                        "width": x1 - x0,
                        "height": y1 - y0,
                        "confidence": 100
                    })

            # 2. Nhánh dự phòng OCR (PDF Scan)
            else:
                # Dropped stacked accents ("cô đông"); text and boxes alike so
                # the highlight still finds the passage (app/ocr_correction.py).
                text, _ = correct_text(ocr_result["text"])
                words_data, _ = correct_words(ocr_result["words"])
                # Then the accents a phrase list cannot name (app/accent_restore.py).
                text, _ = restore_text(text)
                words_data, _ = restore_words(words_data)
                source = "ocr"
                ref_width, ref_height = ocr_result.get("pixel_size", (page_width, page_height))

            if not text:
                continue

            pages.append({
                "page": page_number,
                "text": text,
                "source": source,
                "words": _normalize_words(words_data, ref_width, ref_height)
            })

    return strip_running_lines(pages)
