package com.tho.enterpriseai.document;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.util.Locale;
import java.util.Map;

/**
 * File formats a document may be uploaded in (ADR 0006). The AI service picks
 * its parser by extension; the header check stops a renamed file getting in.
 * Only PDF has pages and word boxes, so only PDF gets the highlighted preview.
 */
public final class DocumentFormats {

    public static final Map<String, String> CONTENT_TYPES = Map.of(
            "pdf", "application/pdf",
            "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "md", "text/markdown; charset=UTF-8",
            "txt", "text/plain; charset=UTF-8",
            "html", "text/html; charset=UTF-8",
            "htm", "text/html; charset=UTF-8");

    /** Bytes read from the start of the upload for the header check. */
    public static final int HEADER_BYTES = 512;

    private DocumentFormats() {
    }

    /** Lower-case extension of an allowed format; 400 for anything else. */
    public static String extensionOf(String fileName) {
        int dot = fileName == null ? -1 : fileName.lastIndexOf('.');
        String extension = dot < 0 ? "" : fileName.substring(dot + 1).toLowerCase(Locale.ROOT);
        if (!CONTENT_TYPES.containsKey(extension)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Chỉ hỗ trợ tệp PDF, Word (.docx), Excel (.xlsx), Markdown, HTML hoặc văn bản (.txt).");
        }
        return extension;
    }

    /** The upload's first bytes must match its extension. */
    public static void checkHeader(String extension, byte[] header) {
        boolean ok = switch (extension) {
            case "pdf" -> startsWith(header, new byte[]{'%', 'P', 'D', 'F', '-'});
            // DOCX and XLSX are ZIP containers.
            case "docx", "xlsx" -> startsWith(header, new byte[]{'P', 'K', 3, 4});
            // Text formats: no NUL byte (binary files have them, UTF-8 text never does).
            default -> header.length > 0 && !containsNul(header);
        };
        if (!ok) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Nội dung tệp không khớp với định dạng ." + extension + ".");
        }
    }

    public static boolean isPdf(String path) {
        return path != null && path.toLowerCase(Locale.ROOT).endsWith(".pdf");
    }

    public static String contentTypeOf(String path) {
        int dot = path == null ? -1 : path.lastIndexOf('.');
        String extension = dot < 0 ? "pdf" : path.substring(dot + 1).toLowerCase(Locale.ROOT);
        return CONTENT_TYPES.getOrDefault(extension, "application/octet-stream");
    }

    private static boolean startsWith(byte[] data, byte[] prefix) {
        if (data.length < prefix.length) {
            return false;
        }
        for (int index = 0; index < prefix.length; index++) {
            if (data[index] != prefix[index]) {
                return false;
            }
        }
        return true;
    }

    private static boolean containsNul(byte[] data) {
        for (byte value : data) {
            if (value == 0) {
                return true;
            }
        }
        return false;
    }
}
