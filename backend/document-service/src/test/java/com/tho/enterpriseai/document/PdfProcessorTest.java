package com.tho.enterpriseai.document;

import org.apache.pdfbox.Loader;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.PDPage;
import org.apache.pdfbox.pdmodel.interactive.documentnavigation.destination.PDPageFitWidthDestination;
import org.apache.pdfbox.rendering.PDFRenderer;
import org.junit.jupiter.api.Test;

import java.awt.image.BufferedImage;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class PdfProcessorTest {

    private final PdfProcessor processor = new PdfProcessor();

    @Test
    void chunksOcrPagesAndKeepsTheirPageNumbers() {
        String text = ("Điều 1. Quyền của cổ đông. " + "Nội dung điều lệ. ".repeat(120)).repeat(2);

        PdfProcessor.PdfContent content = processor.fromPages(
                3,
                List.of(
                        new PdfProcessor.PageText(1, " "),
                        new PdfProcessor.PageText(2, text),
                        new PdfProcessor.PageText(3, "Trang cuối.")
                )
        );

        assertEquals(3, content.pageCount());
        assertFalse(content.chunks().isEmpty());
        assertTrue(content.chunks().stream().allMatch(chunk -> chunk.page() == 2));
        assertEquals(0, content.chunks().get(0).index());
    }

    @Test
    void skipsTableOfContentsPages() {
        String toc = "MỤC LỤC\n"
                + "CHƯƠNG I. ĐỊNH NGHĨA CÁC THUẬT NGỮ ........................ 4\n"
                + "Điều 1. Định nghĩa ........................ 4\n"
                + "Điều 2. Phạm vi điều chỉnh ........................ 5";
        String body = "Điều 1. Quyền của cổ đông. " + "Nội dung điều lệ. ".repeat(80);

        PdfProcessor.PdfContent content = processor.fromPages(
                2,
                List.of(
                        new PdfProcessor.PageText(1, toc),
                        new PdfProcessor.PageText(2, body)
                )
        );

        assertFalse(content.chunks().isEmpty());
        assertTrue(content.chunks().stream().allMatch(chunk -> chunk.page() == 2));
    }

    @Test
    void rejectsPagesWithoutUsableText() {
        IllegalStateException error = assertThrows(
                IllegalStateException.class,
                () -> processor.fromPages(1, List.of(new PdfProcessor.PageText(1, "   ")))
        );

        assertTrue(error.getMessage().contains("OCR"));
    }

    @Test
    void locatesChunkOnWordBoxesForHighlight() {
        String filler = "nội dung điều lện chi tiết. ";
        String page = "Cổ đông có quyền tranh chấp. " + filler.repeat(30);
        List<PdfProcessor.Rect> words = new java.util.ArrayList<>();
        int index = 0;
        for (String token : page.split(" ")) {
            if (token.isBlank()) {
                continue;
            }
            words.add(new PdfProcessor.Rect(
                    0.05 + (index % 10) * 0.05,
                    0.20 + (index / 10) * 0.02,
                    0.04,
                    0.015,
                    token));
            index++;
        }

        PdfProcessor.PdfContent content = processor.fromPages(
                1,
                List.of(new PdfProcessor.PageText(1, page, words))
        );

        assertTrue(content.chunks().size() >= 1);
        List<PdfProcessor.Rect> rects = content.chunks().get(0).highlight();
        assertFalse(rects.isEmpty());
        assertEquals(0.05, rects.get(0).x(), 1e-6);
        assertEquals(0.20, rects.get(0).y(), 1e-6);
    }

    @Test
    void keepsEmptyHighlightWhenWordsDoNotAlignWithText() {
        String page = "Đoạn văn bản hoàn thành " + "nội dung bổ sung chi tiết. ".repeat(40);
        List<PdfProcessor.Rect> words = List.of(
                new PdfProcessor.Rect(0.1, 0.2, 0.1, 0.02, "không"),
                new PdfProcessor.Rect(0.2, 0.2, 0.1, 0.02, "liên"),
                new PdfProcessor.Rect(0.3, 0.2, 0.1, 0.02, "quan")
        );

        PdfProcessor.PdfContent content = processor.fromPages(
                1,
                List.of(new PdfProcessor.PageText(1, page, words))
        );

        assertFalse(content.chunks().isEmpty());
        assertTrue(content.chunks().get(0).highlight().isEmpty());
    }

    @Test
    void overlapStartsAtWordBoundary() {
        StringBuilder text = new StringBuilder();
        for (int i = 0; i < 120; i++) {
            text.append("Câu ").append(i)
                    .append(" nói về việc mua hoặc bán tài sản của Công ty. ");
        }
        List<String> parts = processor.splitText(text.toString());

        assertTrue(parts.size() > 1);
        int searchFrom = 0;
        for (String part : parts) {
            int index = text.indexOf(part, searchFrom);
            assertTrue(index >= 0, "Không tìm thấy chunk trong văn bản gốc");
            assertTrue(
                    part.startsWith("Câu "),
                    "Chunk không bắt đầu ở đầu câu: " + part.substring(0, Math.min(30, part.length()))
            );
            if (index > 0) {
                assertTrue(
                        Character.isWhitespace(text.charAt(index - 1)),
                        "Chunk bắt đầu giữa từ: " + part.substring(0, Math.min(20, part.length()))
                );
            }
            searchFrom = index + 1;
        }
    }

    @Test
    void writesYellowHighlightIntoRealPdf() throws Exception {
        Path file = Files.createTempFile("pdf-highlight", ".pdf");
        try {
            try (PDDocument document = new PDDocument()) {
                document.addPage(new PDPage());
                document.save(file.toFile());
            }

            byte[] highlighted = processor.renderPdfWithHighlight(
                    file, 1, List.of(new PdfProcessor.Rect(0.1, 0.1, 0.8, 0.2, ""))
            );

            try (PDDocument document = Loader.loadPDF(highlighted)) {
                assertEquals(1, document.getNumberOfPages());
                assertTrue(
                        document.getDocumentCatalog().getNames().getDests().getNames()
                                .containsKey("evidence"),
                        "Thiếu named destination để mở đúng vùng vàng"
                );
                // FitH: vừa bề ngang trang, mép trên ngay trên vùng vàng (y từ 0,1 đến 0,3).
                var destination = document.getDocumentCatalog().getNames().getDests()
                        .getNames().get("evidence");
                assertInstanceOf(PDPageFitWidthDestination.class, destination,
                        "Trình xem phải mở vừa bề ngang trang, không phóng to cắt mất lề");
                float pageTop = document.getPage(0).getCropBox().getUpperRightY();
                int top = ((PDPageFitWidthDestination) destination).getTop();
                assertTrue(top > pageTop * 0.9f - 1 && top <= pageTop,
                        "Mép trên phải nằm ngay trên vùng vàng: " + top);
                BufferedImage image = new PDFRenderer(document).renderImage(0, 1f);
                int yellow = 0;
                for (int y = 0; y < image.getHeight(); y++) {
                    for (int x = 0; x < image.getWidth(); x++) {
                        int rgb = image.getRGB(x, y);
                        int red = (rgb >> 16) & 0xff;
                        int green = (rgb >> 8) & 0xff;
                        int blue = rgb & 0xff;
                        if (red > 200 && green > 180 && blue < 140) {
                            yellow++;
                        }
                    }
                }
                assertTrue(yellow > 1000, "Không thấy vùng vàng trong PDF xuất ra");
            }

            byte[] noHighlight = processor.renderPdfWithHighlight(file, 1, List.of());
            try (PDDocument document = Loader.loadPDF(noHighlight)) {
                assertTrue(
                        document.getDocumentCatalog().getNames().getDests().getNames()
                                .containsKey("evidence"),
                        "Thiếu named destination khi chunk không có vùng vàng"
                );
            }
        } finally {
            Files.deleteIfExists(file);
        }
    }

    @Test
    void aBoxMeasuredOnTheTurnedPageLandsOnTheSameSpotOfTheStoredPage() {
        // Stored page 800 x 500; the box is the top-left quarter of the page as shown.
        org.apache.pdfbox.pdmodel.common.PDRectangle box = new org.apache.pdfbox.pdmodel.common.PDRectangle(800, 500);
        PdfProcessor.Rect quarter = new PdfProcessor.Rect(0, 0, 0.5, 0.5, "");
        assertArrayEquals(new float[]{0, 250, 400, 250}, PdfProcessor.toUserSpace(quarter, box, 0), 0.01f);
        assertArrayEquals(new float[]{0, 0, 400, 250}, PdfProcessor.toUserSpace(quarter, box, 90), 0.01f);
        assertArrayEquals(new float[]{400, 0, 400, 250}, PdfProcessor.toUserSpace(quarter, box, 180), 0.01f);
        assertArrayEquals(new float[]{400, 250, 400, 250}, PdfProcessor.toUserSpace(quarter, box, 270), 0.01f);
    }

    @Test
    void aTransformLeftInForceByThePageDoesNotMoveTheYellow() throws Exception {
        Path file = Files.createTempFile("scaled-", ".pdf");
        try {
            try (PDDocument document = new PDDocument()) {
                PDPage page = new PDPage(new org.apache.pdfbox.pdmodel.common.PDRectangle(600, 800));
                document.addPage(page);
                // Like the scans that draw their image under "cm" and never restore it.
                try (org.apache.pdfbox.pdmodel.PDPageContentStream content =
                             new org.apache.pdfbox.pdmodel.PDPageContentStream(document, page)) {
                    content.transform(new org.apache.pdfbox.util.Matrix(0.5f, 0, 0, 0.5f, 300, 400));
                }
                document.save(file.toFile());
            }
            byte[] highlighted = processor.renderPdfWithHighlight(
                    file, 1, List.of(new PdfProcessor.Rect(0, 0, 0.5, 0.5, "")));
            try (PDDocument document = Loader.loadPDF(highlighted)) {
                BufferedImage image = new PDFRenderer(document).renderImage(0, 0.5f);
                int topLeft = 0;
                int elsewhere = 0;
                for (int y = 0; y < image.getHeight(); y++) {
                    for (int x = 0; x < image.getWidth(); x++) {
                        int rgb = image.getRGB(x, y);
                        boolean yellow = ((rgb >> 16) & 0xff) > 200 && ((rgb >> 8) & 0xff) > 180 && (rgb & 0xff) < 120;
                        if (yellow && x < image.getWidth() / 2 && y < image.getHeight() / 2) {
                            topLeft++;
                        } else if (yellow) {
                            elsewhere++;
                        }
                    }
                }
                assertTrue(topLeft > 25000, "Vùng vàng phải phủ cả góc trên trái: " + topLeft);
                assertEquals(0, elsewhere, "Phép biến đổi của trang đã đẩy vùng vàng đi chỗ khác");
            }
        } finally {
            Files.deleteIfExists(file);
        }
    }

    @Test
    void aScanStoredTurnedIsHighlightedWhereTheReaderSeesThePassage() throws Exception {
        Path file = Files.createTempFile("turned-", ".pdf");
        try {
            try (PDDocument document = new PDDocument()) {
                PDPage page = new PDPage(new org.apache.pdfbox.pdmodel.common.PDRectangle(800, 500));
                page.setRotation(270);
                document.addPage(page);
                document.save(file.toFile());
            }
            // Top-left quarter of the page as shown (500 wide, 800 high once turned).
            byte[] highlighted = processor.renderPdfWithHighlight(
                    file, 1, List.of(new PdfProcessor.Rect(0, 0, 0.5, 0.5, "")));
            try (PDDocument document = Loader.loadPDF(highlighted)) {
                BufferedImage image = new PDFRenderer(document).renderImage(0, 0.5f);
                assertEquals(250, image.getWidth());
                int inside = 0;
                int outside = 0;
                for (int y = 0; y < image.getHeight(); y++) {
                    for (int x = 0; x < image.getWidth(); x++) {
                        int rgb = image.getRGB(x, y);
                        boolean yellow = ((rgb >> 16) & 0xff) > 200 && ((rgb >> 8) & 0xff) > 180 && (rgb & 0xff) < 120;
                        if (yellow && x < image.getWidth() / 2 && y < image.getHeight() / 2) {
                            inside++;
                        } else if (yellow) {
                            outside++;
                        }
                    }
                }
                assertTrue(inside > 15000, "Vùng vàng phải phủ góc trên trái của trang như người đọc thấy: " + inside);
                assertEquals(0, outside, "Không được tô ra ngoài vùng dẫn chứng");
            }
        } finally {
            Files.deleteIfExists(file);
        }
    }

    private List<PdfProcessor.Rect> locate(List<PdfProcessor.Rect> page, List<String> passage) {
        return processor.locateInPages(java.util.Map.of(1, page), 1, 1, String.join(" ", passage)).lines();
    }

    /** Words laid out ten to a line from the top of the page, then a page number on its own line. */
    private static List<PdfProcessor.Rect> pageWords(List<String> words, boolean pageNumber) {
        List<PdfProcessor.Rect> rects = new java.util.ArrayList<>();
        for (int i = 0; i < words.size(); i++) {
            rects.add(new PdfProcessor.Rect(0.1 + 0.08 * (i % 10), 0.1 + 0.03 * (i / 10), 0.07, 0.02, words.get(i)));
        }
        if (pageNumber) {
            rects.add(new PdfProcessor.Rect(0.5, 0.95, 0.02, 0.02, "21"));
        }
        return rects;
    }

    private static List<String> words(String prefix, int count) {
        List<String> out = new java.util.ArrayList<>();
        for (int i = 0; i < count; i++) {
            out.add(prefix + i);
        }
        return out;
    }

    @Test
    void highlightsAPassageThatSitsWhollyOnThePage() {
        List<String> before = words("truoc", 20);
        List<String> passage = words("Điều", 25);
        List<String> all = new java.util.ArrayList<>(before);
        all.addAll(passage);
        all.addAll(words("sau", 15));

        List<PdfProcessor.Rect> lines = locate(pageWords(all, true), passage);

        // Words 20..44: lines 3, 4 and 5 of the page.
        assertEquals(3, lines.size());
        assertEquals(0.1 + 0.03 * 2, lines.get(0).y(), 1e-9);
    }

    @Test
    void highlightsTheHeadOfAPassageThatRunsOnToTheNextPage() {
        // Only the first 12 of 30 words are on this page; the page ends with its number.
        List<String> passage = words("Điều", 30);
        List<String> all = new java.util.ArrayList<>(words("truoc", 18));
        all.addAll(passage.subList(0, 12));

        List<PdfProcessor.Rect> lines = locate(pageWords(all, true), passage);

        assertFalse(lines.isEmpty(), "Đoạn chạy sang trang sau phải được tô phần đầu");
        // Words 18..29: the end of line 2 and line 3; the page number is not highlighted.
        assertEquals(2, lines.size());
        assertTrue(lines.stream().allMatch(line -> line.y() < 0.9), "Không tô số trang");
    }

    @Test
    void ignoresAHeadTooShortToTrust() {
        List<String> passage = words("Điều", 30);
        List<String> all = new java.util.ArrayList<>(words("truoc", 25));
        all.addAll(passage.subList(0, 5));

        assertTrue(locate(pageWords(all, false), passage).isEmpty());
    }

    @Test
    void stepsOverAFewWordsThatOnlyThePageOrOnlyThePassageHas() {
        // The page has a footnote mark and a page number inside the passage; the passage
        // has two words (a dropped line break artefact) that the page does not.
        List<String> passage = words("Điều", 40);
        List<String> page = new java.util.ArrayList<>(words("truoc", 10));
        page.addAll(passage.subList(0, 12));
        page.add("(1)");
        page.add("21");
        page.addAll(passage.subList(12, 25));
        page.addAll(passage.subList(27, 40));
        page.addAll(words("sau", 10));

        List<PdfProcessor.Rect> lines = locate(pageWords(page, false), passage);

        // Words 10..49 of the page: lines 2 to 5.
        assertEquals(4, lines.size());
        assertEquals(0.1 + 0.03, lines.get(0).y(), 1e-9);
    }

    @Test
    void findsAPassageOnTheNextPageWhenItsFirstPageHoldsOnlyTheOverlap() {
        List<String> passage = words("Điều", 30);
        java.util.Map<Integer, List<PdfProcessor.Rect>> pages = java.util.Map.of(
                7, pageWords(words("khac", 40), true),
                8, pageWords(passage, true));

        PdfProcessor.Located located = processor.locateInPages(pages, 7, 8, "ty. " + String.join(" ", passage));

        assertEquals(8, located.page());
        assertEquals(3, located.lines().size());
    }

    @Test
    void leavesAPassageThatIsNotOnItsPagesUnhighlighted() {
        java.util.Map<Integer, List<PdfProcessor.Rect>> pages = java.util.Map.of(
                7, pageWords(words("khac", 40), true));

        PdfProcessor.Located located = processor.locateInPages(pages, 7, 8, String.join(" ", words("Điều", 30)));

        assertEquals(7, located.page());
        assertTrue(located.lines().isEmpty());
    }
}
