package com.tho.enterpriseai.document;

import com.tho.enterpriseai.security.CurrentUser;
import com.tho.enterpriseai.security.Roles;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * A KB1 citation opened as its original PDF with the passage highlighted, like an
 * uploaded document's (DocumentService.renderChunkPdf). The words of the passage's
 * pages come from the AI service (OCR for a scan), the passage is found and drawn
 * with the same PdfProcessor. The result is kept on disk: the first opening takes a
 * few seconds of OCR, later ones are immediate. The reader's role is checked by the
 * AI service on every opening, cached or not.
 */
@Service
public class KbSourceService {

    private static final Logger logger = LoggerFactory.getLogger(KbSourceService.class);
    /** Chunk ids are "chk-" plus hex; anything else never reaches a file name. */
    private static final Pattern CHUNK_ID = Pattern.compile("[A-Za-z0-9_-]{1,128}");
    /** Part of the cached file name: raise it when drawing changes, so old drawings are not served. */
    static final String DRAWING = "r3";

    private final AiKbSourceClient client;
    private final PdfProcessor pdfProcessor;
    private final CurrentUser currentUser;
    private final Path cacheDir;

    public KbSourceService(
            AiKbSourceClient client,
            PdfProcessor pdfProcessor,
            CurrentUser currentUser,
            @Value("${app.upload-dir}") String uploadDir
    ) {
        this.client = client;
        this.pdfProcessor = pdfProcessor;
        this.currentUser = currentUser;
        this.cacheDir = Paths.get(uploadDir).toAbsolutePath().normalize().resolve("kb-highlights");
    }

    public byte[] highlightedPdf(String chunkId) {
        if (chunkId == null || !CHUNK_ID.matcher(chunkId).matches()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Mã đoạn trích không hợp lệ.");
        }
        String role = currentUser.role();
        List<String> roles = Roles.ADMIN.equals(role) ? null : Roles.readableBy(role);
        // Also the role check: a passage this reader may not read is "not found".
        byte[] original = client.file(chunkId, roles);
        Path cached = cacheDir.resolve(chunkId + "-" + DRAWING + ".pdf");
        try {
            if (Files.isRegularFile(cached)) {
                return Files.readAllBytes(cached);
            }
            byte[] highlighted = render(chunkId, roles, original);
            store(cached, highlighted);
            return highlighted;
        } catch (IOException exception) {
            throw new IllegalStateException("Không tạo được PDF tô vàng: " + exception.getMessage(), exception);
        }
    }

    private byte[] render(String chunkId, List<String> roles, byte[] original) throws IOException {
        AiKbSourceClient.KbSource source = client.source(chunkId, roles);
        Map<Integer, List<PdfProcessor.Rect>> wordsByPage = new HashMap<>();
        if (source.pages() != null) {
            for (AiParseClient.ParseResponse.Page page : source.pages()) {
                wordsByPage.put(page.page(), toWords(page.words()));
            }
        }
        PdfProcessor.Located located = pdfProcessor.locateInPages(
                wordsByPage, source.pageStart(), source.pageEnd(), source.content() == null ? "" : source.content());
        if (located.lines().isEmpty()) {
            logger.info("KB passage {} not found on pages {}-{} of {}: opened at its page without highlight",
                    chunkId, source.pageStart(), source.pageEnd(), source.fileName());
        }
        Path file = Files.createTempFile("kb-source-", ".pdf");
        try {
            Files.write(file, original);
            return pdfProcessor.renderPdfWithHighlight(file, located.page(), located.lines());
        } finally {
            Files.deleteIfExists(file);
        }
    }

    private void store(Path cached, byte[] pdf) {
        try {
            Files.createDirectories(cacheDir);
            Path partial = Files.createTempFile(cacheDir, "kb-", ".part");
            Files.write(partial, pdf);
            Files.move(partial, cached, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        } catch (IOException exception) {
            // Only the next opening is slower.
            logger.warn("Could not keep the highlighted KB passage {}: {}", cached.getFileName(), exception.getMessage());
        }
    }

    private static List<PdfProcessor.Rect> toWords(List<AiParseClient.ParseResponse.Word> words) {
        if (words == null) {
            return List.of();
        }
        return words.stream()
                .filter(word -> word.text() != null && !word.text().isBlank())
                .map(word -> new PdfProcessor.Rect(word.x(), word.y(), word.w(), word.h(), word.text()))
                .toList();
    }
}
