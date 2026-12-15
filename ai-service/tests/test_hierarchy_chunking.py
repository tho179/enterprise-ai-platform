import unittest
from app.adaptive_chunker import AdaptiveChunker
from app.knowledge_graph.extract import pages_to_nodes


class TestChunkingBoundary(unittest.TestCase):
    def test_no_orphan_empty_path_chunk(self):
        pages = [
            {"page": 4, "text": "Lời nói đầu của công ty, đoạn mở đầu chưa vào chương nào."},
            {"page": 4, "text": "CHƯƠNG II\nCHẾ ĐỘ LAO ĐỘNG."},
            {"page": 5, "text": "Điều 5. Thử việc."},
            {"page": 5, "text": "Nội dung thử việc chi tiết."},
        ]
        chunks = AdaptiveChunker().chunk_nodes(pages_to_nodes(pages))
        self.assertGreater(len(chunks), 0)
        self.assertEqual(sum(1 for c in chunks if not c.metadata.get("section_path")), 0)

    def test_page_range_and_section_type(self):
        pages = [
            {"page": 4, "text": "CHƯƠNG II\nCHẾ ĐỘ LAO ĐỘNG."},
            {"page": 5, "text": "Điều 5. Thử việc."},
            {"page": 6, "text": "Nội dung thử việc chi tiết, kéo dài thêm để đủ độ dài chunk."},
        ]
        chunks = AdaptiveChunker().chunk_nodes(pages_to_nodes(pages))
        for c in chunks:
            self.assertIn("page_start", c.metadata)
            self.assertIn("page_end", c.metadata)
            self.assertLessEqual(c.metadata["page_start"], c.metadata["page_end"])
            self.assertIsNotNone(c.metadata.get("section_type"))

    def test_sentence_split_keeps_outline(self):
        ch = AdaptiveChunker()
        sents = ch._split_sentences(
            "1. Mục đích của quy chế này rất rõ ràng. Nội dung tiếp theo. "
            "1.1. Phạm vi áp dụng cụ thể. Giải thích thêm."
        )
        self.assertTrue(sents[0].startswith("1. Mục đích"))
        self.assertTrue(any(s.startswith("1.1. Phạm vi") for s in sents))


class TestShortSections(unittest.TestCase):
    """A short Điều is content: it used to vanish under min_chunk_size."""

    BODY = ("Nội dung quy định chi tiết của điều khoản này áp dụng cho toàn bộ "
            "người lao động trong công ty. ") * 3

    def _chunks(self, text):
        from app.api.v1.extract import build_extract_chunks
        return build_extract_chunks([{"page": 1, "text": text}])

    def _paths(self, chunks):
        return [c.sectionPath[-1] for c in chunks]

    def test_short_article_with_body_is_kept(self):
        chunks = self._chunks(
            f"Chương I. QUY ĐỊNH CHUNG\n\nĐiều 1. Phạm vi\n{self.BODY}\n\n"
            f"Điều 2. Hiệu lực\nCó hiệu lực từ ngày ký.\n\nĐiều 3. Thi hành\n{self.BODY}"
        )
        self.assertEqual(self._paths(chunks), ["Điều 1. Phạm vi", "Điều 2. Hiệu lực", "Điều 3. Thi hành"])
        short = chunks[1]
        self.assertIn("Có hiệu lực từ ngày ký", short.content)
        self.assertEqual(short.sectionPath, ["Chương I. QUY ĐỊNH CHUNG", "Điều 2. Hiệu lực"])

    def test_container_heading_alone_is_still_dropped(self):
        chunks = self._chunks(f"Chương I. QUY ĐỊNH CHUNG\n\nĐiều 1. Phạm vi\n{self.BODY}")
        self.assertFalse(any(c.content.startswith("Chương I") for c in chunks))

    def test_empty_article_heading_is_dropped(self):
        chunks = self._chunks(f"Điều 1. Phạm vi\n{self.BODY}\n\nĐiều 2. Hiệu lực\n\nĐiều 3. Thi hành\n{self.BODY}")
        self.assertEqual(self._paths(chunks), ["Điều 1. Phạm vi", "Điều 3. Thi hành"])

    def test_heading_line_carrying_its_rule_is_kept(self):
        chunks = self._chunks(f"Điều 1. Phạm vi\n{self.BODY}\n\nĐiều 2. Hiệu lực: Có hiệu lực từ ngày ký.")
        self.assertEqual(self._paths(chunks)[-1], "Điều 2. Hiệu lực: Có hiệu lực từ ngày ký.")

    def test_short_last_section_is_kept(self):
        chunks = self._chunks(f"Điều 1. Phạm vi\n{self.BODY}\n\nĐiều 9. Hiệu lực\nCó hiệu lực từ ngày ký.")
        self.assertIn("Có hiệu lực từ ngày ký", chunks[-1].content)

    def test_short_preamble_is_still_dropped(self):
        chunks = self._chunks(f"CÔNG TY CỔ PHẦN ABC\n\nĐiều 1. Phạm vi\n{self.BODY}")
        self.assertEqual(self._paths(chunks), ["Điều 1. Phạm vi"])

    def test_tail_piece_of_a_long_section_is_still_dropped(self):
        ch = AdaptiveChunker(chunk_size=100, chunk_overlap=0)
        nodes = [{"text": "Điều 1. Phạm vi", "section_path": ["Điều 1. Phạm vi"], "page": 1},
                 {"text": "a" * 95 + ". Hết.", "section_path": ["Điều 1. Phạm vi"], "page": 1}]
        self.assertTrue(all(len(c.content) >= ch.min_chunk_size for c in ch.chunk_nodes(nodes)))


if __name__ == "__main__":
    unittest.main()
