package com.tho.enterpriseai.document;

import com.tho.enterpriseai.document.dto.*;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/documents")
public class DocumentController {

    private final DocumentService documentService;
    private final KbSourceService kbSourceService;

    public DocumentController(DocumentService documentService, KbSourceService kbSourceService) {
        this.documentService = documentService;
        this.kbSourceService = kbSourceService;
    }

    /**
     * Tệp PDF gốc của một trích dẫn từ cơ sở tri thức (KB1), đã tô vàng đoạn dẫn chứng.
     */
    @GetMapping("/kb-sources/{chunkId}/highlighted")
    public ResponseEntity<byte[]> kbSourceHighlightedPdf(@PathVariable String chunkId) {
        byte[] pdf = kbSourceService.highlightedPdf(chunkId);
        return ResponseEntity.ok()
                .header("Content-Disposition", "inline; filename=\"kb-source-highlighted.pdf\"")
                .contentType(MediaType.APPLICATION_PDF)
                .body(pdf);
    }

    /**
     * Tệp gốc (phiên bản hiện hành). PDF mở trực tiếp; định dạng khác (ADR 0006)
     * tải về, kèm CSP sandbox để một tệp HTML tải lên không chạy script.
     */
    @GetMapping("/{id}/file")
    public ResponseEntity<org.springframework.core.io.FileSystemResource> openFile(@PathVariable UUID id) {
        DocumentService.StoredPdf pdf = documentService.openCurrentPdf(id);
        String path = pdf.file().toString();
        boolean isPdf = DocumentFormats.isPdf(path);
        String fileName = pdf.version().getFileName() == null ? "document" : pdf.version().getFileName();
        ContentDisposition disposition = (isPdf ? ContentDisposition.inline() : ContentDisposition.attachment())
                .filename(fileName, StandardCharsets.UTF_8)
                .build();
        ResponseEntity.BodyBuilder response = ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, disposition.toString())
                .header("X-Content-Type-Options", "nosniff")
                .contentType(MediaType.parseMediaType(DocumentFormats.contentTypeOf(path)));
        if (!isPdf) {
            response.header("Content-Security-Policy", "sandbox");
        }
        return response.body(new org.springframework.core.io.FileSystemResource(pdf.file()));
    }

    /**
     * Ảnh trang PDF chứa đoạn trích dẫn, đã tô vàng vùng dẫn chứng.
     */
    @GetMapping("/{id}/chunks/{chunkId}/preview")
    public ResponseEntity<byte[]> chunkPreview(@PathVariable UUID id, @PathVariable String chunkId) {
        byte[] image = documentService.renderChunkPreview(id, chunkId);
        return ResponseEntity.ok()
                .contentType(MediaType.IMAGE_PNG)
                .body(image);
    }

    /**
     * Toàn bộ PDF gốc với đoạn dẫn chứng đã tô vàng, để nhúng trình xem PDF thật.
     */
    @GetMapping("/{id}/chunks/{chunkId}/highlighted")
    public ResponseEntity<byte[]> chunkHighlightedPdf(@PathVariable UUID id, @PathVariable String chunkId) {
        byte[] pdf = documentService.renderChunkPdf(id, chunkId);
        return ResponseEntity.ok()
                .header("Content-Disposition", "inline; filename=\"document-highlighted.pdf\"")
                .contentType(MediaType.APPLICATION_PDF)
                .body(pdf);
    }

    @GetMapping
    public ResponseEntity<DocumentListDto> list(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) String category,
            @RequestParam(required = false) String status
    ) {
        return ResponseEntity.ok(documentService.list(q, category, status));
    }

    @GetMapping("/{id}")
    public ResponseEntity<DocumentDetailDto> get(@PathVariable UUID id) {
        return ResponseEntity.ok(documentService.get(id));
    }

    @GetMapping("/{id}/versions")
    public ResponseEntity<List<DocumentVersionDto>> versions(@PathVariable UUID id) {
        return ResponseEntity.ok(documentService.versions(id));
    }

    @GetMapping("/{id}/chunks")
    public ResponseEntity<List<DocumentChunkDto>> chunks(
            @PathVariable UUID id,
            @RequestParam(required = false) String q
    ) {
        return ResponseEntity.ok(documentService.chunks(id, q));
    }

    @PostMapping("/upload")
    public ResponseEntity<UploadTicketDto> upload(
            @RequestParam String documentCode,
            @RequestParam String title,
            @RequestParam String category,
            @RequestParam(required = false) String allowedRoles,
            @RequestParam(required = false) String authority,
            @RequestParam(required = false) String domain,
            @RequestParam(required = false) String sensitivity,
            @RequestParam(required = false) String ownerEmail,
            @RequestParam("file") MultipartFile file
    ) {
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(documentService.upload(
                documentCode, title, category, allowedRoles, authority, domain, sensitivity, ownerEmail, file));
    }

    /** Reads the opening of a file and proposes the form's fields; nothing is stored (ADR 0022). */
    @PostMapping("/suggest-fields")
    public FieldSuggestionsDto suggestFields(
            @RequestParam String sensitivity,
            @RequestParam("file") MultipartFile file
    ) {
        return documentService.suggestFields(sensitivity, file);
    }

    /** The IT staff propose a ticket's solution for the knowledge base; an administrator reviews it like any upload. */
    @PostMapping("/it-guides")
    public ResponseEntity<UploadTicketDto> proposeItGuide(@RequestBody ItGuideRequest request) {
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(documentService.proposeItGuide(request));
    }

    @PostMapping("/{id}/versions")
    public ResponseEntity<UploadTicketDto> uploadVersion(
            @PathVariable UUID id,
            @RequestParam("file") MultipartFile file
    ) {
        return ResponseEntity.status(HttpStatus.ACCEPTED)
                .body(documentService.uploadVersion(id, file));
    }

    @PostMapping("/versions/{versionId}/retry")
    public ResponseEntity<UploadTicketDto> retry(@PathVariable UUID versionId) {
        return ResponseEntity.status(HttpStatus.ACCEPTED)
                .body(documentService.retry(versionId));
    }

    @PostMapping("/versions/{versionId}/reindex")
    public ResponseEntity<UploadTicketDto> reindex(@PathVariable UUID versionId) {
        return ResponseEntity.status(HttpStatus.ACCEPTED)
                .body(documentService.reindex(versionId));
    }

    /** Administrator only (SecurityConfig: POST /api/documents/versions/**). */
    @PostMapping("/versions/{versionId}/highlights")
    public ResponseEntity<IngestionService.HighlightRebuild> rebuildHighlights(@PathVariable UUID versionId) {
        return ResponseEntity.ok(documentService.rebuildHighlights(versionId));
    }

    @PatchMapping("/versions/{versionId}/current")
    public ResponseEntity<DocumentVersionDto> setCurrent(@PathVariable UUID versionId) {
        return ResponseEntity.ok(documentService.setCurrent(versionId));
    }

    @DeleteMapping
    public ResponseEntity<Map<String, Integer>> delete(@RequestBody List<UUID> ids) {
        return ResponseEntity.ok(Map.of("deleted", documentService.delete(ids)));
    }
}
