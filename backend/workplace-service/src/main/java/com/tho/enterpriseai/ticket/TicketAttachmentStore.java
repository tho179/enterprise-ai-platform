package com.tho.enterpriseai.ticket;

import com.tho.enterpriseai.config.ApiException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/**
 * Files attached to IT tickets (a screenshot of the error, a log), stored next
 * to the uploaded documents under <upload-dir>/tickets/<ticket id>/. The stored
 * name is generated; the original name is kept only for display and download.
 */
@Component
public class TicketAttachmentStore {

    static final long MAX_BYTES = 10L * 1024 * 1024;

    /** Allowed extensions and the media type each is served with. */
    static final Map<String, String> TYPES = Map.of(
            "png", "image/png",
            "jpg", "image/jpeg",
            "jpeg", "image/jpeg",
            "pdf", "application/pdf",
            "txt", "text/plain",
            "log", "text/plain",
            "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");

    public record Stored(String path, long size, String type, String originalName) {
    }

    private final Path root;

    public TicketAttachmentStore(@Value("${app.upload-dir}") String uploadDir) {
        this.root = Paths.get(uploadDir).toAbsolutePath().normalize().resolve("tickets");
    }

    public Stored save(UUID ticketId, MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw ApiException.badRequest("ATTACHMENT_EMPTY", "Vui lòng chọn tệp đính kèm.");
        }
        if (file.getSize() > MAX_BYTES) {
            throw new ApiException(HttpStatus.PAYLOAD_TOO_LARGE, "ATTACHMENT_TOO_LARGE", "Tệp đính kèm vượt quá 10 MB.");
        }
        String originalName = displayName(file.getOriginalFilename());
        String extension = extensionOf(originalName);
        String type = TYPES.get(extension);
        if (type == null) {
            throw ApiException.badRequest("ATTACHMENT_TYPE",
                    "Chỉ nhận ảnh PNG/JPG, PDF, TXT/LOG, DOCX hoặc XLSX.");
        }
        Path folder = root.resolve(ticketId.toString());
        Path target = folder.resolve(UUID.randomUUID() + "." + extension);
        try (InputStream input = file.getInputStream()) {
            Files.createDirectories(folder);
            Files.copy(input, target, StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException exception) {
            throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "ATTACHMENT_IO", "Không lưu được tệp đính kèm.");
        }
        return new Stored(target.toString(), file.getSize(), type, originalName);
    }

    public Path open(String storedPath) {
        Path file = Paths.get(storedPath).toAbsolutePath().normalize();
        if (!file.startsWith(root) || !Files.isRegularFile(file)) {
            throw ApiException.notFound("Không tìm thấy tệp đính kèm.");
        }
        return file;
    }

    public void deleteQuietly(String storedPath) {
        if (storedPath == null) {
            return;
        }
        try {
            Path file = Paths.get(storedPath).toAbsolutePath().normalize();
            if (file.startsWith(root)) {
                Files.deleteIfExists(file);
            }
        } catch (IOException ignored) {
            // an orphan file is harmless; the row no longer points to it
        }
    }

    /** The name a person gave the file, without any folder part. */
    static String displayName(String name) {
        String base = name == null ? "" : name.replace('\\', '/');
        base = base.substring(base.lastIndexOf('/') + 1).replaceAll("[\\r\\n\"]", "").trim();
        if (base.isEmpty()) {
            return "tep-dinh-kem";
        }
        return base.length() > 200 ? base.substring(base.length() - 200) : base;
    }

    static String extensionOf(String name) {
        int dot = name.lastIndexOf('.');
        return dot < 0 ? "" : name.substring(dot + 1).toLowerCase(Locale.ROOT);
    }
}
