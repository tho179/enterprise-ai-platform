package com.tho.enterpriseai.document;

import org.apache.pdfbox.Loader;
import org.apache.pdfbox.pdmodel.PDDestinationNameTreeNode;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.PDDocumentCatalog;
import org.apache.pdfbox.pdmodel.PDDocumentNameDictionary;
import org.apache.pdfbox.pdmodel.PDPage;
import org.apache.pdfbox.pdmodel.PDPageContentStream;
import org.apache.pdfbox.pdmodel.common.PDRectangle;
import org.apache.pdfbox.pdmodel.graphics.blend.BlendMode;
import org.apache.pdfbox.pdmodel.graphics.state.PDExtendedGraphicsState;
import org.apache.pdfbox.pdmodel.interactive.documentnavigation.destination.PDPageDestination;
import org.apache.pdfbox.pdmodel.interactive.documentnavigation.destination.PDPageFitDestination;
import org.apache.pdfbox.pdmodel.interactive.documentnavigation.destination.PDPageFitWidthDestination;
import org.apache.pdfbox.text.PDFTextStripper;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;

@Component
public class PdfProcessor {

    /** Shortest head of a passage, at the bottom of a page, that is trusted to be it. */
    private static final int MIN_PARTIAL_WORDS = 8;
    /** First words of a passage that may be missing from its page (an overlap printed earlier). */
    private static final int MAX_HEAD_SKIP = 12;
    /** Most words that only the page or only the passage may have in a row. */
    private static final int MAX_SKIP = 12;
    private static final int MAX_CHARS = 1400;
    private static final int OVERLAP_CHARS = 160;
    private static final int MAX_OVERLAP_CHARS = 400;
    private static final String EVIDENCE_DESTINATION = "evidence";
    private static final int MIN_CHARS = 40;
    // Dòng mục lục có dấu chấm/gạch dẫn trang (vd "Điều 1. Định nghĩa...... 4").
    private static final Pattern TOC_LEADER = Pattern.compile("(?:\\.{4,}|…{2,}|_{4,})");

    public PdfContent extract(Path file) {
        try (PDDocument pdf = Loader.loadPDF(file.toFile())) {
            int pageCount = pdf.getNumberOfPages();
            List<PageText> pages = new ArrayList<>();
            for (int pageNumber = 1; pageNumber <= pageCount; pageNumber++) {
                PDFTextStripper stripper = new PDFTextStripper();
                stripper.setSortByPosition(true);
                stripper.setStartPage(pageNumber);
                stripper.setEndPage(pageNumber);
                String text = clean(stripper.getText(pdf));
                if (!text.isBlank()) {
                    pages.add(new PageText(pageNumber, text, List.of()));
                }
            }
            return chunkPages(
                    pageCount,
                    pages,
                    "PDF không có lớp văn bản để trích xuất. Tệp scan cần OCR trước khi nạp."
            );
        } catch (IOException exception) {
            throw new IllegalStateException("Không đọc được tệp PDF: " + exception.getMessage(), exception);
        }
    }

    public PdfContent fromPages(int pageCount, List<PageText> pages) {
        return chunkPages(
                pageCount,
                pages,
                "Không trích xuất được văn bản từ PDF, kể cả OCR."
        );
    }

    private PdfContent chunkPages(int pageCount, List<PageText> pages, String emptyMessage) {
        List<ExtractedChunk> chunks = new ArrayList<>();
        int chunkIndex = 0;

        for (PageText page : pages) {
            String text = clean(page.text());
            if (text.isBlank() || isTableOfContents(text)) {
                continue;
            }
            List<Rect> pageWords = page.words();
            for (String part : splitText(text)) {
                if (part.length() < MIN_CHARS) {
                    continue;
                }
                if (!chunks.isEmpty() && chunks.get(chunks.size() - 1).content().equals(part)) {
                    continue;
                }
                chunks.add(new ExtractedChunk(
                        chunkIndex++,
                        page.page(),
                        part,
                        locate(pageWords, part)
                ));
            }
        }

        if (chunks.isEmpty()) {
            throw new IllegalStateException(emptyMessage);
        }
        return new PdfContent(pageCount, chunks);
    }

    /**
     * Định vị đoạn văn bản trong dòng từ của trang, trả về 1 khung mỗi dòng
     * (tọa độ tỷ lệ 0..1) để frontend/giám định tô vàng số đường dẫn chứng.
     * Trả về rỗng nếu không khớp đủ (tài liệu nạp từ PDFBox fallback không có words).
     */
    private List<Rect> locate(List<Rect> pageWords, String chunkContent) {
        if (pageWords == null || pageWords.isEmpty() || chunkContent.isBlank()) {
            return List.of();
        }
        Map<String, String> foldCache = new HashMap<>();
        List<String> pageTokens = new ArrayList<>(pageWords.size());
        for (Rect word : pageWords) {
            pageTokens.add(fold(foldCache, word.text()));
        }
        String[] chunkTokens = fold(foldCache, chunkContent).split(" ");
        List<String> validChunkTokens = new ArrayList<>(chunkTokens.length);
        for (String token : chunkTokens) {
            if (!token.isBlank()) {
                validChunkTokens.add(token);
            }
        }
        if (validChunkTokens.isEmpty()) {
            return List.of();
        }
        String[] targets = validChunkTokens.toArray(new String[0]);
        String[] tokens = pageTokens.toArray(new String[0]);

        // Start wherever a page word is one of the first words of the passage (its very
        // first words may be an overlap with the passage before, printed elsewhere), then
        // walk both in step, stepping over a few words that only one of them has: a page
        // number, a footnote mark, a line the chunker dropped.
        Alignment best = null;
        int heads = Math.min(targets.length, MAX_HEAD_SKIP + 1);
        for (int start = 0; start < tokens.length; start++) {
            for (int head = 0; head < heads; head++) {
                if (tokens[start].equals(targets[head])) {
                    Alignment candidate = align(tokens, targets, start, head);
                    if (best == null || candidate.hits() > best.hits()) {
                        best = candidate;
                    }
                    break;
                }
            }
            if (best != null && best.hits() == targets.length) {
                break;
            }
        }
        // Cần khớp phần lớn nội dung mới tin được là đoạn này; phần đầu của một đoạn chạy
        // sang trang sau còn phải đủ dài để không khớp nhầm vài từ chung chung.
        if (best == null
                || best.hits() < Math.min(targets.length, MIN_PARTIAL_WORDS)
                || best.hits() * 2 < best.passageWords()) {
            return List.of();
        }
        // From the first to the last matching word: not the page number after it.
        return groupLines(pageWords.subList(best.firstWord(), best.lastWord() + 1));
    }

    /** Where a passage lies among the words of a page, and how many of its words agree. */
    private record Alignment(int firstWord, int lastWord, int passageWords, int hits) {
    }

    private static Alignment align(String[] page, String[] passage, int start, int head) {
        int i = start;
        int j = head;
        int hits = 0;
        int last = start;
        while (i < page.length && j < passage.length) {
            if (page[i].equals(passage[j])) {
                hits++;
                last = i;
                i++;
                j++;
                continue;
            }
            int walked = j - head;
            if (walked >= 20 && hits * 3 < walked) {
                break;      // not this passage: stop early
            }
            int step = resync(page, passage, i, j);
            if (step > 0) {
                i += step;
            } else if (step < 0) {
                j -= step;
            } else {
                i++;
                j++;
            }
        }
        return new Alignment(start, last, j - head, hits);
    }

    /** Words to skip on the page (&gt; 0) or in the passage (&lt; 0) until two words agree again; 0 if none. */
    private static int resync(String[] page, String[] passage, int i, int j) {
        for (int skip = 1; skip <= MAX_SKIP; skip++) {
            if (agree(page, passage, i + skip, j)) {
                return skip;
            }
            if (agree(page, passage, i, j + skip)) {
                return -skip;
            }
        }
        return 0;
    }

    private static boolean agree(String[] page, String[] passage, int i, int j) {
        return i + 1 < page.length && j + 1 < passage.length
                && page[i].equals(passage[j]) && page[i + 1].equals(passage[j + 1]);
    }

    /** Một đoạn đã định vị: trang có đoạn và các khung dòng cần tô (rỗng nếu không tìm thấy). */
    public record Located(int page, List<Rect> lines) {
    }

    /**
     * Định vị đoạn trên trang đầu của nó, rồi các trang sau trong phạm vi của đoạn: trang
     * đầu ghi nhận cho đoạn đôi khi chỉ chứa phần chồng lấn với đoạn trước.
     */
    public Located locateInPages(Map<Integer, List<Rect>> wordsByPage, int pageStart, int pageEnd, String content) {
        for (int page = pageStart; page <= Math.max(pageStart, pageEnd); page++) {
            List<Rect> lines = locate(wordsByPage.getOrDefault(page, List.of()), content);
            if (!lines.isEmpty()) {
                return new Located(page, lines);
            }
        }
        return new Located(pageStart, List.of());
    }

    private static String fold(Map<String, String> cache, String value) {
        return cache.computeIfAbsent(value, PdfProcessor::foldToken);
    }

    /**
     * Bỏ dấu tiếng Việt (ổ -> o, đ -> d), lowercase và nén khoảng trắng để text
     * của chunk khớp được với chuỗi từ khi OCR/extract đã làm lệch dấu.
     */
    private static String foldToken(String token) {
        String decomposed = java.text.Normalizer.normalize(token, java.text.Normalizer.Form.NFD);
        StringBuilder out = new StringBuilder(decomposed.length());
        for (int i = 0; i < decomposed.length(); ) {
            int codePoint = decomposed.codePointAt(i);
            int type = Character.getType(codePoint);
            boolean isCombining = type == Character.NON_SPACING_MARK || type == Character.COMBINING_SPACING_MARK;
            boolean isWhitespace = Character.isSpaceChar(codePoint) || Character.isWhitespace(codePoint);
            if (!isCombining) {
                out.append(isWhitespace ? ' ' : foldCodePoint(codePoint));
            }
            i += Character.charCount(codePoint);
        }
        return out.toString();
    }

    private static char foldCodePoint(int codePoint) {
        if (codePoint == 0x0110 || codePoint == 0x0111) {
            return 'd';
        }
        return (char) Character.toLowerCase(codePoint);
    }

    /** Gom các từ rời rạc theo dòng (y gần nhau) thành khung 1 dòng. */
    private static List<Rect> groupLines(List<Rect> words) {
        List<Rect> lines = new ArrayList<>();
        for (Rect word : words) {
            if (!lines.isEmpty()) {
                Rect current = lines.get(lines.size() - 1);
                double sameLineTolerance = 0.5 * (current.h() + word.h());
                if (Math.abs(current.y() - word.y()) <= sameLineTolerance) {
                    lines.set(lines.size() - 1, current.merge(word));
                    continue;
                }
            }
            lines.add(word);
        }
        return lines;
    }

    /** Trang mục lục: từ 3 dòng có dấu dẫn trang trở lên — bỏ khỏi kho tri thức. */
    private boolean isTableOfContents(String text) {
        int leaderLines = 0;
        for (String line : text.split("\n")) {
            if (TOC_LEADER.matcher(line).find()) {
                leaderLines++;
            }
        }
        return leaderLines >= 3;
    }

    private String clean(String raw) {
        return raw
                .replace("\u0000", " ")
                .replaceAll("[\\t\\x0B\\f\\r]+", " ")
                .replaceAll(" {2,}", " ")
                .replaceAll("\\n{3,}", "\n\n")
                .trim();
    }

    List<String> splitText(String text) {
        List<String> parts = new ArrayList<>();
        int start = 0;
        while (start < text.length()) {
            int end = Math.min(start + MAX_CHARS, text.length());
            if (end < text.length()) {
                int boundary = findBoundary(text, start, end);
                if (boundary > start + MAX_CHARS / 2) {
                    end = boundary;
                }
            }
            String part = text.substring(start, end).trim();
            if (!part.isBlank()) {
                parts.add(part);
            }
            if (end >= text.length()) {
                break;
            }
            start = Math.max(start + 1, nextChunkStart(text, end));
        }
        return parts;
    }

    /**
     * Điểm bắt đầu chunk kế tiếp: lùi về đầu câu gần nhất (tối đa
     * MAX_OVERLAP_CHARS) để câu trả lời không mở đầu giữa câu/mid-word.
     */
    private int nextChunkStart(String text, int end) {
        int floor = Math.max(0, end - MAX_OVERLAP_CHARS);
        for (int i = end - 1; i >= floor; i--) {
            char current = text.charAt(i);
            boolean sentenceEnd = current == '.' || current == '!' || current == '?'
                    || current == ';';
            if (sentenceEnd && (i + 1 >= text.length() || Character.isWhitespace(text.charAt(i + 1)))) {
                int next = i + 1;
                while (next < end && Character.isWhitespace(text.charAt(next))) {
                    next++;
                }
                return next;
            }
        }
        int newline = text.lastIndexOf('\n', end - 1);
        if (newline >= floor) {
            int next = newline + 1;
            while (next < end && Character.isWhitespace(text.charAt(next))) {
                next++;
            }
            return next;
        }
        int candidate = Math.max(0, end - OVERLAP_CHARS);
        while (candidate < end && candidate > 0 && !Character.isWhitespace(text.charAt(candidate - 1))) {
            candidate++;
        }
        while (candidate < end && Character.isWhitespace(text.charAt(candidate))) {
            candidate++;
        }
        return candidate;
    }

    private int findBoundary(String text, int start, int end) {
        int lowerBound = start + MAX_CHARS / 2;
        int[] candidates = {
                text.lastIndexOf("\n\n", end),
                text.lastIndexOf(". ", end),
                text.lastIndexOf("; ", end),
                text.lastIndexOf("\n", end),
                text.lastIndexOf(' ', end)
        };
        for (int candidate : candidates) {
            if (candidate > lowerBound) {
                return candidate + 1;
            }
        }
        return end;
    }

    /** Khung chữ theo tỷ lệ 0..1 so với trang (x, y góc trên trái). */
    public record Rect(double x, double y, double w, double h, String text) {

        public Rect merge(Rect other) {
            double newX = Math.min(x, other.x);
            double newY = Math.min(y, other.y);
            double right = Math.max(x + w, other.x + other.w);
            double bottom = Math.max(y + h, other.y + other.h);
            return new Rect(newX, newY, right - newX, bottom - newY, text);
        }
    }

    public record PageText(int page, String text, List<Rect> words) {

        public PageText(int page, String text) {
            this(page, text, List.of());
        }
    }

    public record ExtractedChunk(int index, int page, String content, List<Rect> highlight) {
    }

    public record PdfContent(int pageCount, List<ExtractedChunk> chunks) {
    }

    /**
     * Render một trang PDF thành PNG và phủ khung vàng bán trong suốt lên vùng
     * dẫn chứng (tọa độ tỷ lệ 0..1 so với trang) phục vụ xem trích dẫn.
     */
    public byte[] renderPageWithHighlight(Path file, int pageNumber, List<Rect> rects, float scale) {
        try (PDDocument pdf = Loader.loadPDF(file.toFile())) {
            if (pageNumber < 1 || pageNumber > pdf.getNumberOfPages()) {
                throw new IllegalStateException("Trang " + pageNumber + " ngoài phạm vi tài liệu.");
            }
            org.apache.pdfbox.rendering.PDFRenderer renderer = new org.apache.pdfbox.rendering.PDFRenderer(pdf);
            java.awt.image.BufferedImage image = renderer.renderImage(pageNumber - 1, scale);
            java.awt.Graphics2D graphics = image.createGraphics();
            int width = image.getWidth();
            int height = image.getHeight();
            graphics.setColor(new java.awt.Color(255, 234, 0, 110));
            for (Rect rect : rects) {
                graphics.fillRect(
                        (int) Math.max(0, rect.x() * width),
                        (int) Math.max(0, rect.y() * height),
                        (int) Math.min(width - rect.x() * width, rect.w() * width + 1),
                        (int) Math.min(height - rect.y() * height, rect.h() * height + 1)
                );
            }
            graphics.dispose();
            try (java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream()) {
                javax.imageio.ImageIO.write(image, "png", out);
                return out.toByteArray();
            }
        } catch (IOException exception) {
            throw new IllegalStateException("Không render được trang PDF: " + exception.getMessage(), exception);
        }
    }

    /**
     * Trả về PDF gốc đã vẽ đè khung vàng lên trang chứa dẫn chứng (tọa độ tỷ lệ
     * 0..1, gốc trên trái) để trình xem PDF thật hiển thị đúng vùng bôi vàng.
     */
    public byte[] renderPdfWithHighlight(Path file, int pageNumber, List<Rect> rects) {
        try (PDDocument pdf = Loader.loadPDF(file.toFile())) {
            if (pageNumber < 1 || pageNumber > pdf.getNumberOfPages()) {
                throw new IllegalStateException("Trang " + pageNumber + " ngoài phạm vi tài liệu.");
            }
            PDPage page = pdf.getPage(pageNumber - 1);
            PDRectangle box = page.getCropBox();
            // Mép trên của vùng vàng cao nhất; không có vùng vàng thì là đầu trang.
            float maxY = box.getUpperRightY();
            if (!rects.isEmpty()) {
                maxY = -Float.MAX_VALUE;
                // resetContext: a page's own content may leave a transform in force (a
                // scan drawn with "cm" and no closing "Q"); drawn after it, the yellow
                // would be scaled and moved off the passage.
                try (PDPageContentStream content = new PDPageContentStream(
                        pdf, page, PDPageContentStream.AppendMode.APPEND, true, true)) {
                    content.setNonStrokingColor(new java.awt.Color(255, 234, 0));
                    // Nhân bản màu để chữ/ảnh scan bên dưới vẫn đọc được.
                    PDExtendedGraphicsState blend = new PDExtendedGraphicsState();
                    blend.setBlendMode(BlendMode.MULTIPLY);
                    content.setGraphicsStateParameters(blend);
                    for (Rect rect : rects) {
                        float[] area = toUserSpace(rect, box, page.getRotation());
                        content.addRect(area[0], area[1], area[2], area[3]);
                        content.fill();
                        maxY = Math.max(maxY, area[1] + area[3]);
                    }
                }
            }
            addEvidenceDestination(pdf, page, maxY);
            try (java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream()) {
                pdf.save(out);
                return out.toByteArray();
            }
        } catch (IOException exception) {
            throw new IllegalStateException("Không tạo được PDF bôi vàng: " + exception.getMessage(), exception);
        }
    }

    /**
     * Điểm đến có tên để trình xem PDF nhảy thẳng tới vùng vàng thay vì mở ở
     * đầu trang; fragment #nameddest=evidence dùng được cả với blob URL.
     * Dùng FitH (vừa bề ngang trang, mép trên ngay trên vùng vàng) chứ không
     * dùng FitR: FitR phóng to đúng khung vùng vàng nên trình xem cắt mất
     * hai bên trang và người đọc thấy trang bị lệch.
     */
    /**
     * Khung dẫn chứng (tỷ lệ 0..1, gốc trên trái của trang như người đọc thấy, tức đã
     * xoay theo /Rotate: OCR và lớp chữ đều đo trên trang đã xoay) đổi sang tọa độ
     * gốc của PDF (gốc dưới trái, chưa xoay): {x, y, rộng, cao}. Bản scan lưu xoay
     * 90/180/270 độ mà vẽ thẳng tỷ lệ lên trang gốc thì vệt vàng rơi sai chỗ.
     */
    static float[] toUserSpace(Rect rect, PDRectangle box, int rotation) {
        int turn = ((rotation % 360) + 360) % 360;
        float width = box.getWidth();
        float height = box.getHeight();
        boolean sideways = turn == 90 || turn == 270;
        double shownWidth = sideways ? height : width;
        double shownHeight = sideways ? width : height;
        double left = rect.x() * shownWidth;
        double top = rect.y() * shownHeight;
        double right = (rect.x() + rect.w()) * shownWidth;
        double bottom = (rect.y() + rect.h()) * shownHeight;
        // Hai góc đối diện, đổi sang trang chưa xoay với trục y hướng xuống.
        double[][] corners = {{left, top}, {right, bottom}};
        double minX = Double.MAX_VALUE, minY = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, maxY = -Double.MAX_VALUE;
        for (double[] corner : corners) {
            double dx = corner[0];
            double dy = corner[1];
            double x = switch (turn) {
                case 90 -> dy;
                case 180 -> width - dx;
                case 270 -> width - dy;
                default -> dx;
            };
            double y = switch (turn) {
                case 90 -> height - dx;
                case 180 -> height - dy;
                case 270 -> dx;
                default -> dy;
            };
            minX = Math.min(minX, x);
            maxX = Math.max(maxX, x);
            minY = Math.min(minY, y);
            maxY = Math.max(maxY, y);
        }
        return new float[]{
                box.getLowerLeftX() + (float) minX,
                box.getLowerLeftY() + (float) (height - maxY),
                (float) (maxX - minX),
                (float) (maxY - minY)};
    }

    private void addEvidenceDestination(
            PDDocument pdf, PDPage page, float top
    ) throws IOException {
        float margin = 12f;
        PDDocumentCatalog catalog = pdf.getDocumentCatalog();
        PDDocumentNameDictionary names = catalog.getNames();
        if (names == null) {
            names = new PDDocumentNameDictionary(catalog);
            catalog.setNames(names);
        }
        PDDestinationNameTreeNode destinations = names.getDests();
        Map<String, PDPageDestination> entries =
                destinations == null ? new HashMap<>() : destinations.getNames();
        entries = entries == null ? new HashMap<>() : new HashMap<>(entries);

        PDRectangle box = page.getCropBox();
        if (page.getRotation() % 360 == 0) {
            PDPageFitWidthDestination destination = new PDPageFitWidthDestination();
            destination.setPage(page);
            destination.setTop((int) Math.min(box.getUpperRightY(), Math.ceil(top + margin)));
            entries.put(EVIDENCE_DESTINATION, destination);
        } else {
            // Trang lưu xoay: "mép trên" của FitH là một trục khác tùy trình xem, nên
            // mở cả trang có vùng vàng thay vì nhảy tới một vị trí có thể sai.
            PDPageFitDestination destination = new PDPageFitDestination();
            destination.setPage(page);
            entries.put(EVIDENCE_DESTINATION, destination);
        }

        if (destinations == null) {
            destinations = new PDDestinationNameTreeNode();
            names.setDests(destinations);
        }
        destinations.setNames(entries);
    }
}
