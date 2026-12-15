package com.tho.enterpriseai.document;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.document.dto.*;
import com.tho.enterpriseai.security.CurrentUser;
import com.tho.enterpriseai.security.Roles;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDateTime;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.UUID;
import java.util.regex.Pattern;

@Service
public class DocumentService {

    private static final Logger logger = LoggerFactory.getLogger(DocumentService.class);
    private static final long MAX_FILE_BYTES = 25L * 1024 * 1024;
    private static final Pattern DOCUMENT_CODE = Pattern.compile("^[A-Za-z0-9-]{1,32}$");
    private static final List<String> KNOWN_ROLES = List.of("EMPLOYEE", "MANAGER", "IT_SUPPORT", "ADMIN");
    /** Who reviews versions (ADR 0003) and therefore also sees the unapproved ones. */
    private static final List<String> REVIEWERS = List.of("MANAGER", "ADMIN");

    private final DocumentRepository documentRepository;
    private final DocumentVersionRepository versionRepository;
    private final DocumentChunkRepository chunkRepository;
    private final IngestionTaskRepository taskRepository;
    private final IngestionService ingestionService;
    private final IngestionQueue ingestionQueue;
    private final AiIngestClient aiIngestClient;
    private final DocumentComparisonService comparisons;
    private final AiFieldClient fieldClient;
    private final CurrentUser currentUser;
    private final PdfProcessor pdfProcessor;
    private final Path uploadDir;
    /** ADR 0003: every new version waits for a reviewer before it reaches the AI stores. */
    private final boolean reviewRequired;

    public DocumentService(
            DocumentRepository documentRepository,
            DocumentVersionRepository versionRepository,
            DocumentChunkRepository chunkRepository,
            IngestionTaskRepository taskRepository,
            IngestionService ingestionService,
            IngestionQueue ingestionQueue,
            AiIngestClient aiIngestClient,
            DocumentComparisonService comparisons,
            AiFieldClient fieldClient,
            CurrentUser currentUser,
            PdfProcessor pdfProcessor,
            @Value("${app.upload-dir}") String uploadDir,
            @Value("${app.documents.review-required:true}") boolean reviewRequired
    ) {
        this.reviewRequired = reviewRequired;
        this.documentRepository = documentRepository;
        this.versionRepository = versionRepository;
        this.chunkRepository = chunkRepository;
        this.taskRepository = taskRepository;
        this.ingestionService = ingestionService;
        this.ingestionQueue = ingestionQueue;
        this.aiIngestClient = aiIngestClient;
        this.comparisons = comparisons;
        this.fieldClient = fieldClient;
        this.currentUser = currentUser;
        this.pdfProcessor = pdfProcessor;
        this.uploadDir = Paths.get(uploadDir).toAbsolutePath().normalize();
    }

    public UploadTicketDto upload(
            String documentCode,
            String title,
            String category,
            String allowedRoles,
            MultipartFile file
    ) {
        return upload(documentCode, title, category, allowedRoles, null, null, null, null, file);
    }

    /** Upload with governance labels; a blank label takes the default for the category. */
    public UploadTicketDto upload(
            String documentCode,
            String title,
            String category,
            String allowedRoles,
            String authority,
            String domain,
            String sensitivity,
            String ownerEmail,
            MultipartFile file
    ) {
        String code = normalizeCode(documentCode);
        String access = normalizeRoles(allowedRoles);
        String cleanTitle = normalizeText(title, "Tiêu đề tài liệu", 200);
        String cleanCategory = normalizeText(category, "Danh mục", 64);
        String cleanAuthority = DocumentLabels.check(authority, DocumentLabels.AUTHORITIES,
                DocumentLabels.authorityFor(cleanCategory), "Mức ràng buộc");
        String cleanDomain = DocumentLabels.check(domain, DocumentLabels.DOMAINS,
                DocumentLabels.domainFor(cleanCategory), "Lĩnh vực");
        String cleanSensitivity = DocumentLabels.check(sensitivity, DocumentLabels.SENSITIVITIES,
                DocumentLabels.SENSITIVITY_INTERNAL, "Mức nhạy cảm");
        // A manager's upload is theirs to look after; only an administrator names someone else.
        String owner = !"ADMIN".equals(currentUser.role()) || ownerEmail == null || ownerEmail.isBlank()
                ? currentUser.email() : ownerEmail.trim();

        if (documentRepository.existsByDocumentCodeIgnoreCase(code)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Mã tài liệu đã tồn tại.");
        }

        StoredFile stored = store(file);
        try {
            refuseKnownFile(stored.hash());
            LocalDateTime now = LocalDateTime.now();
            DocumentEntity document = documentRepository.save(DocumentEntity.builder()
                    .documentCode(code)
                    .title(cleanTitle)
                    .category(cleanCategory)
                    .allowedRoles(access)
                    .authority(cleanAuthority)
                    .domain(cleanDomain)
                    .sensitivity(cleanSensitivity)
                    .ownerEmail(owner)
                    .nextReviewDate(now.toLocalDate().plusMonths(DocumentLabels.REVIEW_PERIOD_MONTHS))
                    .createdBy(currentUser.fullName())
                    .createdAt(now)
                    .updatedAt(now)
                    .build());

            DocumentVersionEntity version = versionRepository.save(DocumentVersionEntity.builder()
                    .documentId(document.getId())
                    .versionNumber(1)
                    .status("PROCESSING")
                    .chunkCount(0)
                    .pageCount(0)
                    .current(true)
                    .fileHash(stored.hash())
                    .fileName(stored.fileName())
                    .storagePath(stored.path().toString())
                    .createdBy(currentUser.fullName())
                    .createdById(currentUser.id())
                    .createdAt(now)
                    .reviewStatus(initialReviewStatus())
                    .build());

            IngestionTaskEntity task = createTask(document.getId(), version.getId(), IngestionTaskEntity.Kind.PROCESS);
            ingestionQueue.submit(task);
            return new UploadTicketDto(task.getId(), version.getId(), document.getId());
        } catch (RuntimeException exception) {
            deleteQuietly(stored.path());
            throw exception;
        }
    }

    /**
     * A resolved ticket's solution, written up by the IT staff, as a new document of
     * the IT domain. It follows the normal path: nothing reaches the AI before an
     * administrator approves it. One guide per ticket ("HD-" + ticket code).
     */
    public UploadTicketDto proposeItGuide(ItGuideRequest request) {
        String title = normalizeText(request.title(), "Tiêu đề tài liệu", 200);
        String content = normalizeText(request.content(), "Nội dung hướng dẫn", 20_000);
        String code = normalizeCode("HD-" + (request.ticketCode() == null ? "" : request.ticketCode().trim()));
        if (documentRepository.existsByDocumentCodeIgnoreCase(code)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "Cách xử lý của ticket này đã được đề xuất vào kho tri thức.");
        }
        return upload(code, title, "Hướng dẫn", "IT_SUPPORT", DocumentLabels.AUTHORITY_GUIDANCE,
                "cong_nghe_thong_tin", DocumentLabels.SENSITIVITY_INTERNAL, null,
                MarkdownFile.of(code + ".md", "# " + title + "\n\n" + content + "\n"));
    }

    public UploadTicketDto uploadVersion(UUID documentId, MultipartFile file) {
        DocumentEntity document = findDocument(documentId);
        requireMayAddVersion(document);
        List<DocumentVersionEntity> versions = versionRepository.findByDocumentId(documentId);
        boolean processing = versions.stream().anyMatch(item -> "PROCESSING".equals(item.getStatus()));
        if (processing) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Vui lòng đợi phiên bản trước nạp xong.");
        }

        StoredFile stored = store(file);
        try {
            refuseKnownFile(stored.hash());
            int nextVersion = versions.stream()
                    .mapToInt(DocumentVersionEntity::getVersionNumber)
                    .max()
                    .orElse(0) + 1;
            LocalDateTime now = LocalDateTime.now();
            // What the document is to the others ("new edition of X") holds for its next version too.
            DocumentVersionEntity published = versions.stream()
                    .filter(item -> item.isCurrent() && item.isApproved())
                    .findFirst().orElseGet(DocumentVersionEntity::new);
            DocumentVersionEntity version = versionRepository.save(DocumentVersionEntity.builder()
                    .relation(published.getRelation())
                    .relationTarget(published.getRelationTarget())
                    .relationTargetTitle(published.getRelationTargetTitle())
                    .relationBy(published.getRelationBy())
                    .relationAt(published.getRelationAt())
                    .documentId(document.getId())
                    .versionNumber(nextVersion)
                    .status("PROCESSING")
                    .chunkCount(0)
                    .pageCount(0)
                    .current(false)
                    .fileHash(stored.hash())
                    .fileName(stored.fileName())
                    .storagePath(stored.path().toString())
                    .createdBy(currentUser.fullName())
                    .createdById(currentUser.id())
                    .createdAt(now)
                    .reviewStatus(initialReviewStatus())
                    .build());
            document.setUpdatedAt(now);
            documentRepository.save(document);

            IngestionTaskEntity task = createTask(document.getId(), version.getId(), IngestionTaskEntity.Kind.PROCESS);
            ingestionQueue.submit(task);
            return new UploadTicketDto(task.getId(), version.getId(), document.getId());
        } catch (RuntimeException exception) {
            deleteQuietly(stored.path());
            throw exception;
        }
    }

    public UploadTicketDto retry(UUID versionId) {
        DocumentVersionEntity version = versionRepository.findById(versionId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy phiên bản."));
        if (!"FAILED".equals(version.getStatus())) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Chỉ có thể nạp lại phiên bản đang lỗi.");
        }
        Path file = Path.of(version.getStoragePath());
        if (!Files.exists(file)) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST, "Tệp gốc không còn trên máy chủ, vui lòng tải phiên bản mới.");
        }

        chunkRepository.deleteByVersionId(version.getId());
        version.setStatus("PROCESSING");
        version.setChunkCount(0);
        version.setErrorMessage(null);
        versionRepository.save(version);

        IngestionTaskEntity task = createTask(version.getDocumentId(), version.getId(), IngestionTaskEntity.Kind.PROCESS);
        ingestionQueue.submit(task);
        return new UploadTicketDto(task.getId(), version.getId(), version.getDocumentId());
    }

    /** Re-chunk and re-embed the current version from its stored PDF. */
    public UploadTicketDto reindex(UUID versionId) {
        DocumentVersionEntity version = versionRepository.findById(versionId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy phiên bản."));
        if (!"INGESTED".equals(version.getStatus()) || !version.isCurrent()) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Chỉ nạp lại được phiên bản hiện hành đã nạp xong.");
        }
        if (!version.isApproved() || findDocument(version.getDocumentId()).isRetired()) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Chỉ nạp lại được phiên bản đã duyệt của tài liệu còn hiệu lực.");
        }
        if (!Files.exists(Path.of(version.getStoragePath()))) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST, "Tệp gốc không còn trên máy chủ, vui lòng tải phiên bản mới.");
        }

        version.setStatus("PROCESSING");
        version.setErrorMessage(null);
        versionRepository.save(version);

        IngestionTaskEntity task = createTask(version.getDocumentId(), version.getId(), IngestionTaskEntity.Kind.REINDEX);
        ingestionQueue.submit(task);
        return new UploadTicketDto(task.getId(), version.getId(), version.getDocumentId());
    }

    /** Tính lại vùng tô vàng còn thiếu của một phiên bản PDF đã nạp (IngestionService.rebuildHighlights). */
    public IngestionService.HighlightRebuild rebuildHighlights(UUID versionId) {
        DocumentVersionEntity version = versionRepository.findById(versionId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy phiên bản."));
        if (!"INGESTED".equals(version.getStatus())) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Chỉ tính lại được phiên bản đã nạp xong.");
        }
        requirePdf(version);
        existingFile(version);
        return ingestionService.rebuildHighlights(version);
    }

    public DocumentListDto list(String q, String category, String status) {
        String keyword = (q == null || q.isBlank()) ? null : q.trim();
        String cat = (category == null || category.isBlank()) ? null : category.trim();
        String stat = (status == null || status.isBlank()) ? null : status.trim();

        boolean reviewer = isReviewer();
        List<DocumentSummaryDto> items = documentRepository.findByFilters(keyword, cat, stat)
                .stream()
                .filter(this::canRead)
                .map(document -> {
                    DocumentVersionEntity current = currentVersion(document.getId());
                    // Not yet published: only reviewers see a document whose current version waits for review.
                    if (current == null || (!reviewer && !current.isApproved())) {
                        return null;
                    }
                    return summary(document, current);
                })
                .filter(dto -> dto != null)
                .toList();

        return new DocumentListDto(items, items.size());
    }

    public DocumentDetailDto get(UUID id) {
        DocumentEntity document = findDocument(id);
        boolean reviewer = isReviewer();
        List<DocumentVersionDto> versions = versionRepository
                .findByDocumentIdOrderByVersionNumberDesc(id)
                .stream()
                .filter(version -> reviewer || version.isApproved())
                .map(this::toVersionDto)
                .toList();
        DocumentVersionEntity current = currentVersion(id);
        if (current == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Tài liệu chưa có phiên bản.");
        }
        return new DocumentDetailDto(
                document.getId(),
                document.getDocumentCode(),
                document.getTitle(),
                document.getCategory(),
                document.getCreatedAt(),
                document.getUpdatedAt(),
                document.getCreatedBy(),
                toVersionDto(current),
                versions,
                DocumentReviewService.governance(document),
                comparisons.replacement(document)
        );
    }

    public record StoredPdf(DocumentVersionEntity version, Path file) {
    }

    public List<DocumentVersionDto> versions(UUID id) {
        findDocument(id);
        boolean reviewer = isReviewer();
        return versionRepository.findByDocumentIdOrderByVersionNumberDesc(id)
                .stream()
                .filter(version -> reviewer || version.isApproved())
                .map(this::toVersionDto)
                .toList();
    }

    public List<DocumentChunkDto> chunks(UUID id, String q) {
        findDocument(id);
        DocumentVersionEntity current = currentVersion(id);
        if (current == null) {
            return List.of();
        }
        String query = q == null ? "" : q.trim().toLowerCase(Locale.ROOT);
        return chunkRepository.findByVersionIdOrderByChunkIndexAsc(current.getId())
                .stream()
                .filter(chunk -> query.isEmpty()
                        || chunk.getContent().toLowerCase(Locale.ROOT).contains(query)
                        || chunk.getSectionPath().toLowerCase(Locale.ROOT).contains(query))
                .map(this::toChunkDto)
                .toList();
    }

    public DocumentVersionDto setCurrent(UUID versionId) {
        DocumentVersionEntity target = versionRepository.findById(versionId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy phiên bản."));
        if (!"INGESTED".equals(target.getStatus())) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Chỉ đặt phiên bản đã nạp làm hiện hành.");
        }
        DocumentEntity document = findDocument(target.getDocumentId());
        // Review gate (ADR 0003): this path re-indexes the target, so it must not
        // let a pending or rejected version into the AI stores.
        if (!target.isApproved() || document.isRetired()) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Chỉ đặt hiện hành được phiên bản đã duyệt của tài liệu còn hiệu lực.");
        }
        if (!target.isCurrent()) {
            // The target's vectors were dropped when a newer version took over.
            // Re-index its stored chunks first; flags change only if that succeeds.
            List<DocumentChunkEntity> chunks = chunkRepository.findByVersionIdOrderByChunkIndexAsc(target.getId());
            if (chunks.isEmpty()) {
                throw new ResponseStatusException(
                        HttpStatus.CONFLICT, "Phiên bản không còn đoạn trích, vui lòng nạp lại tệp.");
            }
            try {
                aiIngestClient.ingest(document, target, chunks);
            } catch (RuntimeException exception) {
                logger.warn("Cannot re-index version {} before making it current", target.getId(), exception);
                throw new ResponseStatusException(
                        HttpStatus.BAD_GATEWAY, "Không ghi lại được vector của phiên bản. Kiểm tra dịch vụ AI rồi thử lại.");
            }
        }
        for (DocumentVersionEntity item : versionRepository.findByDocumentId(document.getId())) {
            boolean current = item.getId().equals(target.getId());
            if (item.isCurrent() != current) {
                item.setCurrent(current);
                versionRepository.save(item);
            }
        }
        document.setUpdatedAt(LocalDateTime.now());
        documentRepository.save(document);
        ingestionService.dropSupersededVectors(document.getId(), target.getId());
        return toVersionDto(target);
    }

    @Transactional
    public int delete(List<UUID> ids) {
        if (ids == null || ids.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Vui lòng chọn tài liệu cần xóa.");
        }
        List<DocumentEntity> documents = documentRepository.findAllById(ids);
        if (documents.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy tài liệu cần xóa.");
        }

        for (DocumentEntity document : documents) {
            boolean processing = versionRepository.findByDocumentId(document.getId()).stream()
                    .anyMatch(version -> "PROCESSING".equals(version.getStatus()));
            if (processing || taskRepository.existsByDocumentIdAndStatus(document.getId(), "PROCESSING")) {
                throw new ResponseStatusException(
                        HttpStatus.CONFLICT,
                        "Không thể xóa \"" + document.getTitle() + "\" khi đang nạp. Vui lòng đợi pipeline hoàn tất.");
            }
        }

        for (DocumentEntity document : documents) {
            try {
                aiIngestClient.deleteDocumentVectors(document.getId().toString());
            } catch (RuntimeException exception) {
                logger.warn("Cannot delete vectors for document {}", document.getId(), exception);
                throw new ResponseStatusException(
                        HttpStatus.BAD_GATEWAY,
                        "Không xóa được vector của tài liệu. Kiểm tra dịch vụ AI rồi thử lại.");
            }
        }

        for (DocumentEntity document : documents) {
            for (DocumentVersionEntity version : versionRepository.findByDocumentId(document.getId())) {
                deleteQuietly(Path.of(version.getStoragePath()));
            }
            taskRepository.deleteByDocumentId(document.getId());
            chunkRepository.deleteByDocumentId(document.getId());
            versionRepository.deleteByDocumentId(document.getId());
            documentRepository.delete(document);
        }
        return documents.size();
    }

    public IngestionStatusDto status(String taskId) {
        IngestionTaskEntity task = taskRepository.findById(taskId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy tác vụ nạp."));
        return new IngestionStatusDto(
                task.getStatus(),
                task.getStep(),
                task.getChunkCount(),
                task.getMessage()
        );
    }

    /**
     * Tệp PDF gốc của phiên bản hiện hành để viewer hiển thị.
     */
    public DocumentVersionEntity currentDocumentVersion(UUID documentId) {
        findDocument(documentId);
        DocumentVersionEntity version = versionRepository
                .findByDocumentIdAndCurrentTrue(documentId)
                .orElseGet(() -> versionRepository
                        .findFirstByDocumentIdOrderByVersionNumberDesc(documentId)
                        .orElseThrow(() -> new ResponseStatusException(
                                HttpStatus.NOT_FOUND, "Tài liệu chưa có phiên bản.")));
        return version;
    }

    public StoredPdf openCurrentPdf(UUID documentId) {
        DocumentVersionEntity version = currentDocumentVersion(documentId);
        Path file = Path.of(version.getStoragePath());
        if (!Files.exists(file)) {
            throw new ResponseStatusException(
                    HttpStatus.NOT_FOUND, "Tệp gốc không còn trên máy chủ.");
        }
        return new StoredPdf(version, file);
    }

    private record ChunkSelection(DocumentVersionEntity version, DocumentChunkEntity chunk) {
    }

    /**
     * Chunk của phiên bản hiện hành, hoặc phiên bản cũ mà lịch sử chat còn
     * trích dẫn — để mở lại PDF cũ vẫn đúng tệp và đúng vùng tô vàng.
     */
    private ChunkSelection chunkForRendering(UUID documentId, String chunkId) {
        DocumentVersionEntity current = currentDocumentVersion(documentId);
        Optional<DocumentChunkEntity> currentChunk = chunkRepository
                .findByVersionIdAndChunkId(current.getId(), chunkId);
        if (currentChunk.isPresent()) {
            return new ChunkSelection(current, currentChunk.get());
        }

        DocumentChunkEntity historical = chunkRepository
                .findByDocumentIdAndChunkId(documentId, chunkId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy đoạn trích."));
        DocumentVersionEntity version = versionRepository.findById(historical.getVersionId())
                .filter(candidate -> candidate.getDocumentId().equals(documentId))
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy phiên bản của đoạn trích."));
        return new ChunkSelection(version, historical);
    }

    private Path existingFile(DocumentVersionEntity version) {
        Path file = Path.of(version.getStoragePath());
        if (!Files.exists(file)) {
            throw new ResponseStatusException(
                    HttpStatus.NOT_FOUND, "Tệp gốc không còn trên máy chủ.");
        }
        return file;
    }

    /**
     * Ảnh trang PDF của chunk kèm tô vàng các dòng dẫn chứng (highlightJson).
     * Chunk của các phiên bản cũ vẫn preview được để đối chiếu lịch sử.
     */
    public byte[] renderChunkPreview(UUID documentId, String chunkId) {
        ChunkSelection selection = chunkForRendering(documentId, chunkId);
        requirePdf(selection.version());
        List<PdfProcessor.Rect> rects = parseHighlight(selection.chunk().getHighlightJson());
        return pdfProcessor.renderPageWithHighlight(
                existingFile(selection.version()), highlightPage(selection.chunk()), rects, 2.0f);
    }

    /**
     * PDF gốc đã tô vàng dẫn chứng của chunk — dùng cho trình xem PDF thật
     * trong modal trích dẫn, kể cả trích dẫn thuộc phiên bản cũ.
     */
    public byte[] renderChunkPdf(UUID documentId, String chunkId) {
        ChunkSelection selection = chunkForRendering(documentId, chunkId);
        requirePdf(selection.version());
        List<PdfProcessor.Rect> rects = parseHighlight(selection.chunk().getHighlightJson());
        return pdfProcessor.renderPdfWithHighlight(
                existingFile(selection.version()), highlightPage(selection.chunk()), rects);
    }

    private static final java.util.regex.Pattern HIGHLIGHT_PAGE =
            java.util.regex.Pattern.compile("\"p\":([0-9]+)");

    /**
     * Trang có vùng tô vàng: trang đầu của đoạn, trừ khi vùng tô ghi trang khác ("p") vì
     * trang đầu chỉ chứa phần chồng lấn với đoạn trước (IngestionService.toHighlightJson).
     */
    static int highlightPage(DocumentChunkEntity chunk) {
        String json = chunk.getHighlightJson();
        if (json != null) {
            java.util.regex.Matcher matcher = HIGHLIGHT_PAGE.matcher(json);
            if (matcher.find()) {
                return Integer.parseInt(matcher.group(1));
            }
        }
        return chunk.getPageStart();
    }

    private List<PdfProcessor.Rect> parseHighlight(String highlightJson) {
        if (highlightJson == null || highlightJson.isBlank()) {
            return List.of();
        }
        java.util.List<PdfProcessor.Rect> rects = new java.util.ArrayList<>();
        // JSON chỉ gồm số, dấu ngoặc và các khóa cố định -> parse gọn bằng regex.
        java.util.regex.Matcher matcher = java.util.regex.Pattern
                .compile("\"x\":(-?[0-9.]+),\"y\":(-?[0-9.]+),\"w\":([0-9.]+),\"h\":([0-9.]+)")
                .matcher(highlightJson);
        while (matcher.find()) {
            rects.add(new PdfProcessor.Rect(
                    Double.parseDouble(matcher.group(1)),
                    Double.parseDouble(matcher.group(2)),
                    Double.parseDouble(matcher.group(3)),
                    Double.parseDouble(matcher.group(4)),
                    ""));
        }
        return rects;
    }

    private IngestionTaskEntity createTask(UUID documentId, UUID versionId, IngestionTaskEntity.Kind kind) {
        return taskRepository.save(IngestionTaskEntity.builder()
                .id(ingestionService.newTaskId())
                .documentId(documentId)
                .versionId(versionId)
                .kind(kind)
                .status("PROCESSING")
                .step(1)
                .chunkCount(0)
                .message("Đã nhận tệp, chờ xử lý.")
                .updatedAt(LocalDateTime.now())
                .build());
    }

    /** The same file again: stopped before it is read, whatever its name (ADR 0021). */
    private void refuseKnownFile(String hash) {
        for (DocumentVersionEntity version : versionRepository.findByFileHash(hash)) {
            if (DocumentLabels.REVIEW_REJECTED.equals(version.getReviewStatus()) || "FAILED".equals(version.getStatus())) {
                continue;
            }
            DocumentEntity document = documentRepository.findById(version.getDocumentId()).orElse(null);
            if (document == null || document.isRetired()) {
                continue;
            }
            throw ApiException.conflict("DUPLICATE_FILE", canRead(document) && publishedToCurrentUser(document)
                    ? "Tệp này giống hệt “" + document.getTitle() + "” (mã " + document.getDocumentCode()
                            + ", phiên bản " + version.getVersionNumber() + ") đã có trong kho."
                    : "Tệp này giống hệt một tài liệu đã có trong kho mà bạn không có quyền xem. Hãy liên hệ quản trị viên.");
        }
    }

    private DocumentEntity findDocument(UUID id) {
        // A document the user may not read, or not yet published to them, looks the same as a missing one.
        return documentRepository.findById(id)
                .filter(this::canRead)
                .filter(this::publishedToCurrentUser)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "Không tìm thấy tài liệu."));
    }

    /**
     * An administrator adds versions to any document; a manager only to the ones
     * they look after (owner e-mail), so one department cannot replace another's rules.
     */
    private void requireMayAddVersion(DocumentEntity document) {
        if ("ADMIN".equals(currentUser.role())) {
            return;
        }
        boolean owner = document.getOwnerEmail() != null
                && document.getOwnerEmail().equalsIgnoreCase(currentUser.email());
        if (!"MANAGER".equals(currentUser.role()) || !owner) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,
                    "Chỉ người phụ trách tài liệu hoặc quản trị viên mới tải được phiên bản mới.");
        }
    }

    private boolean isReviewer() {
        return REVIEWERS.contains(currentUser.role());
    }

    /** Reviewers see every document; others only those whose current version was approved. */
    private boolean publishedToCurrentUser(DocumentEntity document) {
        if (isReviewer()) {
            return true;
        }
        DocumentVersionEntity current = currentVersion(document.getId());
        return current != null && current.isApproved();
    }

    private boolean canRead(DocumentEntity document) {
        return Roles.mayRead(currentUser.role(), document.allowedRoleList());
    }

    private String normalizeRoles(String value) {
        if (value == null || value.isBlank() || value.trim().equals("*")) {
            return "*";
        }
        List<String> roles = java.util.Arrays.stream(value.split(","))
                .map(role -> role.trim().toUpperCase(Locale.ROOT))
                .filter(role -> !role.isEmpty())
                .distinct()
                .toList();
        if (roles.isEmpty() || !KNOWN_ROLES.containsAll(roles)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Vai trò được phép xem không hợp lệ.");
        }
        return String.join(",", roles);
    }

    private DocumentVersionEntity currentVersion(UUID documentId) {
        return versionRepository.findByDocumentIdAndCurrentTrue(documentId)
                .orElseGet(() -> versionRepository
                        .findFirstByDocumentIdOrderByVersionNumberDesc(documentId)
                        .orElse(null));
    }

    private DocumentSummaryDto summary(DocumentEntity document, DocumentVersionEntity current) {
        return new DocumentSummaryDto(
                document.getId(),
                document.getDocumentCode(),
                document.getTitle(),
                document.getCategory(),
                document.getCreatedAt(),
                document.getUpdatedAt(),
                document.getCreatedBy(),
                toVersionDto(current),
                DocumentReviewService.governance(document)
        );
    }

    private DocumentVersionDto toVersionDto(DocumentVersionEntity version) {
        return new DocumentVersionDto(
                version.getId(),
                version.getDocumentId(),
                version.getVersionNumber(),
                version.getStatus(),
                version.getChunkCount(),
                version.getPageCount(),
                version.isCurrent(),
                version.getFileHash(),
                version.getCreatedAt(),
                version.getCreatedBy(),
                version.getCreatedById(),
                version.getErrorMessage(),
                version.getReviewStatus(),
                version.getReviewedBy(),
                version.getReviewedAt(),
                version.getReviewNote(),
                version.getFileName()
        );
    }

    /** Highlighted previews need pages and word boxes, which only PDF has (ADR 0006). */
    private static void requirePdf(DocumentVersionEntity version) {
        if (!DocumentFormats.isPdf(version.getStoragePath())) {
            throw new ResponseStatusException(HttpStatus.UNSUPPORTED_MEDIA_TYPE,
                    "Xem trước có tô vàng chỉ hỗ trợ PDF; đoạn trích có trong tab Nội dung.");
        }
    }

    private String initialReviewStatus() {
        return reviewRequired ? DocumentLabels.REVIEW_PENDING : DocumentLabels.REVIEW_APPROVED;
    }


    private DocumentChunkDto toChunkDto(DocumentChunkEntity chunk) {
        return new DocumentChunkDto(
                chunk.getId(),
                chunk.getChunkId(),
                chunk.getDocumentId(),
                chunk.getVectorId(),
                chunk.getPageStart(),
                chunk.getPageEnd(),
                chunk.getHeadingLevel(),
                chunk.getSectionPath(),
                chunk.getContent(),
                chunk.getHighlightJson()
        );
    }

    private String normalizeCode(String value) {
        String code = value == null ? "" : value.trim().toUpperCase(Locale.ROOT);
        if (!DOCUMENT_CODE.matcher(code).matches()) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST, "Mã tài liệu chỉ gồm chữ, số và dấu gạch ngang (tối đa 32 ký tự).");
        }
        return code;
    }

    private String normalizeText(String value, String label, int maxLength) {
        String text = value == null ? "" : value.trim();
        if (text.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Vui lòng nhập " + label.toLowerCase() + ".");
        }
        if (text.length() > maxLength) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, label + " quá dài.");
        }
        return text;
    }

    /** Proposals for the upload form, from the opening of a file that is not stored (ADR 0022). */
    public FieldSuggestionsDto suggestFields(String sensitivity, MultipartFile file) {
        requireFile(file);
        if (sensitivity == null || sensitivity.isBlank()) {
            // It decides which models may read the file: never assumed here.
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Vui lòng chọn mức nhạy cảm trước.");
        }
        String label = DocumentLabels.check(sensitivity, DocumentLabels.SENSITIVITIES, null, "Mức nhạy cảm");
        String extension = DocumentFormats.extensionOf(file.getOriginalFilename());
        try (InputStream input = file.getInputStream()) {
            DocumentFormats.checkHeader(extension, input.readNBytes(DocumentFormats.HEADER_BYTES));
        } catch (IOException exception) {
            return FieldSuggestionsDto.none("failed");
        }
        return fieldClient.suggest(file, extension, label);
    }

    private static void requireFile(MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Vui lòng chọn tệp tài liệu.");
        }
        if (file.getSize() > MAX_FILE_BYTES) {
            throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE, "Tệp vượt quá 25 MB.");
        }
    }

    private StoredFile store(MultipartFile file) {
        requireFile(file);
        String original = file.getOriginalFilename() == null ? "tailieu.pdf" : file.getOriginalFilename();
        String fileName = Paths.get(original).getFileName().toString();
        String extension = DocumentFormats.extensionOf(fileName);
        if (fileName.length() > 255) {
            fileName = fileName.substring(fileName.length() - 255);
        }

        Path target = uploadDir.resolve(UUID.randomUUID() + "." + extension);
        try {
            Files.createDirectories(uploadDir);
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            try (InputStream input = file.getInputStream();
                 OutputStream output = Files.newOutputStream(target)) {
                byte[] header = input.readNBytes(DocumentFormats.HEADER_BYTES);
                DocumentFormats.checkHeader(extension, header);
                output.write(header);
                digest.update(header);
                byte[] buffer = new byte[8192];
                int read;
                while ((read = input.read(buffer)) != -1) {
                    output.write(buffer, 0, read);
                    digest.update(buffer, 0, read);
                }
            }
            return new StoredFile(target, HexFormat.of().formatHex(digest.digest()), fileName);
        } catch (ResponseStatusException exception) {
            deleteQuietly(target);
            throw exception;
        } catch (IOException | NoSuchAlgorithmException exception) {
            deleteQuietly(target);
            throw new ResponseStatusException(
                    HttpStatus.INTERNAL_SERVER_ERROR, "Không lưu được tệp tải lên.");
        }
    }

    private void deleteQuietly(Path path) {
        try {
            Files.deleteIfExists(path);
        } catch (IOException ignored) {
            // The file is orphaned but the API error is still returned to the client.
        }
    }

    private record StoredFile(Path path, String hash, String fileName) {
    }
}
