import unittest
import os
from pathlib import Path
from app.document_parser import extract_text_from_pdf

class TestDocumentParser(unittest.TestCase):
    def test_extract_scanned_pdf(self):
        pdf_path = Path("data/documents/dieu_le_sua_doi/Phu_luc_sua_doi_dieu_le_lan_1.pdf")
        if not pdf_path.exists():
            self.skipTest(f"File không tồn tại: {pdf_path}")

        pages = extract_text_from_pdf(str(pdf_path))
        self.assertGreater(len(pages), 0)
        self.assertEqual(pages[0]["source"], "ocr")

    def test_extract_native_pdf(self):
        pdf_path = Path("data/documents/dieu_le_sua_doi/Phu_luc_sua_doi_dieu_le_lan_khac.pdf")
        if not pdf_path.exists():
            self.skipTest(f"File không tồn tại: {pdf_path}")

        pages = extract_text_from_pdf(str(pdf_path))
        self.assertGreater(len(pages), 0)
        self.assertEqual(pages[0]["source"], "native")

    def test_native_pdf_gives_one_box_per_word(self):
        # document-service highlights a passage by matching it word by word,
        # so a box holding a whole line would never match.
        import tempfile
        import pymupdf
        line = "The board has from three to eleven members chosen by the shareholders"
        fd, path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        try:
            with pymupdf.open() as document:
                page = document.new_page()
                page.insert_text((72, 100), line, fontsize=11)
                page.insert_text((72, 120), "Second line of the same page", fontsize=11)
                document.save(path)
            pages = extract_text_from_pdf(path)
        finally:
            os.remove(path)

        self.assertEqual(pages[0]["source"], "native")
        words = pages[0]["words"]
        self.assertEqual(
            [w["text"] for w in words],
            line.split() + "Second line of the same page".split(),
        )
        for word in words:
            self.assertNotIn(" ", word["text"])
            self.assertTrue(0 < word["x"] < 1 and 0 < word["y"] < 1)
            self.assertTrue(0 < word["w"] < 0.2 and 0 < word["h"] < 0.05)
        # Reading order: the words of one line sit left to right on one row.
        first = words[: len(line.split())]
        self.assertEqual(first, sorted(first, key=lambda w: w["x"]))
        self.assertEqual(len({w["y"] for w in first}), 1)

    def _read(self, build, scanned):
        """The page `build` draws, with OCR answering `scanned`."""
        import tempfile
        import pymupdf
        from unittest.mock import patch
        fd, path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        try:
            with pymupdf.open() as document:
                build(document.new_page())
                document.save(path)
            answer = {"text": scanned, "words": [], "pixel_size": (100, 100)}
            with patch("app.document_parser.ocr_page", return_value=answer) as ocr:
                return extract_text_from_pdf(path)[0], ocr.call_count
        finally:
            os.remove(path)

    SIGNATURE = "Signed by the Government Portal on 18.12.2020"

    def _picture(self, page, rect):
        import pymupdf
        page.insert_image(rect, pixmap=pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 8, 8), False))

    def test_a_scan_with_only_a_signature_line_is_read_by_ocr(self):
        def build(page):
            self._picture(page, page.rect)
            page.insert_text((72, 30), self.SIGNATURE, fontsize=8)
        page, calls = self._read(build, "DECREE No. 145/2020 " * 20)
        self.assertEqual((page["source"], calls), ("ocr", 1))
        self.assertIn("145/2020", page["text"])

    def test_a_short_page_with_a_small_logo_stays_text(self):
        import pymupdf

        def build(page):
            self._picture(page, pymupdf.Rect(10, 10, 60, 60))
            page.insert_text((72, 100), self.SIGNATURE, fontsize=8)
        page, calls = self._read(build, "noise " * 100)
        self.assertEqual((page["source"], calls), ("native", 0))

    def test_a_cover_drawn_over_a_picture_keeps_its_text(self):
        def build(page):
            self._picture(page, page.rect)
            page.insert_text((72, 100), self.SIGNATURE, fontsize=8)
        page, _ = self._read(build, "Signed by the G0vernment")
        self.assertEqual(page["source"], "native")


if __name__ == "__main__":
    unittest.main()
