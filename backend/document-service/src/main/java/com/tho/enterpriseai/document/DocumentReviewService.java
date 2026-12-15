package com.tho.enterpriseai.document;

import com.tho.enterpriseai.document.dto.DocumentGovernanceDto;
import com.tho.enterpriseai.document.dto.PendingReviewDto;
import com.tho.enterpriseai.document.dto.UploadTicketDto;
import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.security.CurrentUser;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.event.EventListener;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * Document governance (ADR 0003): review of each version before it reaches the
 * AI stores, labels, and retirement.
 *
 * <ul>
 *   <li>Managers and administrators upload; only an ADMIN approves or rejects,
 *       so a manager's upload always waits for an administrator. An administrator
 *       may approve their own upload (ADR 0013, {@code app.documents.allow-self-review},
 *       default true); the note then says "Tự duyệt". Set it to false for four eyes.</li>
 *   <li>A version that resembles a document already there is approved only after a
 *       person said what it is (ADR 0021, {@link DocumentComparisonService}).</li>
 *   <li>Approving publishes the stored chunks; rejecting keeps the previous
 *       approved version answering.</li>
 *   <li>Retiring removes the document from the AI stores; the record and its
 *       files stay for the audit trail.</li>
 * </ul>
 */
@Service
public class DocumentReviewService {

    private static final Logger logger = LoggerFactory.getLogger(DocumentReviewService.class);
    private static final Set<String> REVIEWER_ROLES = Set.of("ADMIN");
    private static final int MAX_NOTE_CHARS = 1000;

    private final DocumentRepository documentRepository;
    private final DocumentVersionRepository versionRepository;
    private final IngestionTaskRepository taskRepository;
    private final IngestionService ingestionService;
    private final IngestionQueue ingestionQueue;
    private final AiIngestClient aiIngestClient;
    private final DocumentComparisonService comparisons;
    private final EventPublisher events;
    private final CurrentUser currentUser;
    private final boolean allowSelfReview;

    public DocumentReviewService(
            DocumentRepository documentRepository,
            DocumentVersionRepository versionRepository,
            IngestionTaskRepository taskRepository,
            IngestionService ingestionService,
            IngestionQueue ingestionQueue,
            AiIngestClient aiIngestClient,
            DocumentComparisonService comparisons,
            EventPublisher events,
            CurrentUser currentUser,
            @Value("${app.documents.allow-self-review:true}") boolean allowSelfReview
    ) {
        this.documentRepository = documentRepository;
        this.versionRepository = versionRepository;
        this.taskRepository = taskRepository;
        this.ingestionService = ingestionService;
        this.ingestionQueue = ingestionQueue;
        this.aiIngestClient = aiIngestClient;
        this.comparisons = comparisons;
        this.events = events;
        this.currentUser = currentUser;
        this.allowSelfReview = allowSelfReview;
    }

    // ------------------------------------------------------------------ review

    public List<PendingReviewDto> pending() {
        requireReviewer();
        return versionRepository.findByReviewStatusOrderByCreatedAtAsc(DocumentLabels.REVIEW_PENDING).stream()
                .filter(version -> "INGESTED".equals(version.getStatus()))
                .flatMap(version -> documentRepository.findById(version.getDocumentId()).stream()
                        .filter(document -> !document.isRetired())
                        .map(document -> new PendingReviewDto(
                                document.getId(), document.getDocumentCode(), document.getTitle(),
                                version.getId(), version.getVersionNumber(), version.getChunkCount(),
                                version.getPageCount(), version.getCreatedBy(), version.getCreatedById(), version.getCreatedAt(),
                                version.getComparisonVerdict(), version.getRelation(), governance(document))))
                .toList();
    }

    public UploadTicketDto approve(UUID versionId, String note) {
        requireReviewer();
        DocumentVersionEntity version = pendingVersion(versionId);
        DocumentEntity document = activeDocument(version.getDocumentId());
        boolean selfReview = uploadedByCurrentUser(version);
        if (!allowSelfReview && selfReview) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,
                    "Người tải lên không tự duyệt được phiên bản của mình; cần một người duyệt khác.");
        }
        comparisons.requireSettled(document, version);
        String comment = cleanNote(note, false);
        version.setReviewStatus(DocumentLabels.REVIEW_APPROVED);
        version.setReviewedBy(currentUser.fullName());
        version.setReviewedAt(LocalDateTime.now());
        // The history shows that nobody else looked at it.
        version.setReviewNote(!selfReview ? comment
                : comment == null || comment.isBlank() ? "Tự duyệt (người tải lên)." : "Tự duyệt: " + comment);
        version.setStatus("PROCESSING");
        versionRepository.save(version);

        IngestionTaskEntity task = createTask(document.getId(), version.getId(), "Đã duyệt, chờ đưa vào trợ lý AI.");
        ingestionQueue.submit(task);
        logger.info("Version {} of document {} approved by {}", version.getId(), document.getId(), currentUser.email());
        if (!selfReview) {
            tellUploader(version, document, "Phiên bản tài liệu đã được duyệt",
                    "\"" + document.getTitle() + "\" v" + version.getVersionNumber()
                            + " đã được " + currentUser.fullName() + " duyệt và đang được đưa vào trợ lý AI.");
        }
        return new UploadTicketDto(task.getId(), version.getId(), document.getId());
    }

    public void reject(UUID versionId, String note) {
        requireReviewer();
        DocumentVersionEntity version = pendingVersion(versionId);
        activeDocument(version.getDocumentId());
        String reason = cleanNote(note, true);  // validate before changing anything
        version.setReviewStatus(DocumentLabels.REVIEW_REJECTED);
        version.setReviewedBy(currentUser.fullName());
        version.setReviewedAt(LocalDateTime.now());
        version.setReviewNote(reason);
        versionRepository.save(version);
        logger.info("Version {} rejected by {}", version.getId(), currentUser.email());
        documentRepository.findById(version.getDocumentId()).ifPresent(document ->
                tellUploader(version, document, "Phiên bản tài liệu bị từ chối",
                        "\"" + document.getTitle() + "\" v" + version.getVersionNumber()
                                + " bị " + currentUser.fullName() + " từ chối: " + reason));
    }

    /** Reviewers hear of a version once it is processed (IngestionService); workplace-service tells them. */
    @EventListener
    public void onVersionAwaitingReview(IngestionService.VersionAwaitingReview event) {
        documentRepository.findById(event.documentId()).ifPresent(document ->
                events.publish(Events.NOTIFICATION_REQUESTED, new Events.NotificationRequested(
                        null,
                        REVIEWER_ROLES.stream().sorted().toList(),
                        "Tài liệu chờ duyệt",
                        "\"" + document.getTitle() + "\" có phiên bản mới chờ duyệt trước khi đưa vào trợ lý AI.",
                        "/documents/" + document.getId())));
    }

    /** By account id; a version from before uploader ids were kept falls back to the name. */
    private boolean uploadedByCurrentUser(DocumentVersionEntity version) {
        if (version.getCreatedById() != null) {
            return version.getCreatedById().equals(currentUser.id());
        }
        return currentUser.fullName().equals(version.getCreatedBy());
    }

    /** The uploader (usually a manager) hears the outcome; old versions without an id are skipped. */
    private void tellUploader(DocumentVersionEntity version, DocumentEntity document, String title, String body) {
        if (version.getCreatedById() == null || version.getCreatedById().equals(currentUser.id())) {
            return;
        }
        events.publish(Events.NOTIFICATION_REQUESTED, new Events.NotificationRequested(
                version.getCreatedById(), List.of(), title, body, "/documents/" + document.getId()));
    }

    // ------------------------------------------------------------ labels, life

    public DocumentGovernanceDto updateLabels(
            UUID documentId,
            String authority,
            String domain,
            String sensitivity,
            String ownerEmail,
            LocalDate nextReviewDate
    ) {
        requireAdmin();
        DocumentEntity document = findDocument(documentId);
        document.setAuthority(DocumentLabels.check(authority, DocumentLabels.AUTHORITIES, document.getAuthority(), "Mức ràng buộc"));
        document.setDomain(DocumentLabels.check(domain, DocumentLabels.DOMAINS, document.getDomain(), "Lĩnh vực"));
        document.setSensitivity(DocumentLabels.check(sensitivity, DocumentLabels.SENSITIVITIES, document.getSensitivity(), "Mức nhạy cảm"));
        if (ownerEmail != null && !ownerEmail.isBlank()) {
            document.setOwnerEmail(ownerEmail.trim());
        }
        if (nextReviewDate != null) {
            document.setNextReviewDate(nextReviewDate);
        }
        document.setUpdatedAt(LocalDateTime.now());
        documentRepository.save(document);
        // The labels travel with the chunks: re-send the published version.
        republishCurrent(document, "Đang cập nhật nhãn trong trợ lý AI.");
        return governance(document);
    }

    public DocumentGovernanceDto retire(UUID documentId) {
        requireAdmin();
        DocumentEntity document = findDocument(documentId);
        if (document.isRetired()) {
            return governance(document);
        }
        aiIngestClient.deleteDocumentVectors(document.getId().toString());
        document.setLifecycleStatus(DocumentLabels.RETIRED);
        document.setUpdatedAt(LocalDateTime.now());
        documentRepository.save(document);
        logger.info("Document {} retired by {}", document.getId(), currentUser.email());
        return governance(document);
    }

    public DocumentGovernanceDto restore(UUID documentId) {
        requireAdmin();
        DocumentEntity document = findDocument(documentId);
        if (!document.isRetired()) {
            return governance(document);
        }
        document.setLifecycleStatus(DocumentLabels.ACTIVE);
        document.setUpdatedAt(LocalDateTime.now());
        documentRepository.save(document);
        republishCurrent(document, "Đang đưa tài liệu khôi phục vào trợ lý AI.");
        return governance(document);
    }

    // ----------------------------------------------------------------- helpers

    private void republishCurrent(DocumentEntity document, String message) {
        if (document.isRetired()) {
            return;
        }
        versionRepository.findByDocumentIdAndCurrentTrue(document.getId())
                .filter(DocumentVersionEntity::isApproved)
                .filter(version -> "INGESTED".equals(version.getStatus()))
                .ifPresent(version -> ingestionQueue.submit(
                        createTask(document.getId(), version.getId(), message)));
    }

    private DocumentVersionEntity pendingVersion(UUID versionId) {
        DocumentVersionEntity version = versionRepository.findById(versionId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy phiên bản."));
        if (!DocumentLabels.REVIEW_PENDING.equals(version.getReviewStatus())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Phiên bản này không ở trạng thái chờ duyệt.");
        }
        if (!"INGESTED".equals(version.getStatus())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Phiên bản chưa xử lý xong, chưa duyệt được.");
        }
        return version;
    }

    private DocumentEntity activeDocument(UUID documentId) {
        DocumentEntity document = findDocument(documentId);
        if (document.isRetired()) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Tài liệu đã hết hiệu lực.");
        }
        return document;
    }

    private DocumentEntity findDocument(UUID documentId) {
        return documentRepository.findById(documentId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy tài liệu."));
    }

    private IngestionTaskEntity createTask(UUID documentId, UUID versionId, String message) {
        return taskRepository.save(IngestionTaskEntity.builder()
                .id(ingestionService.newTaskId())
                .documentId(documentId)
                .versionId(versionId)
                .kind(IngestionTaskEntity.Kind.PUBLISH)
                .status("PROCESSING")
                .step(4)
                .chunkCount(0)
                .message(message)
                .updatedAt(LocalDateTime.now())
                .build());
    }

    private void requireReviewer() {
        if (!REVIEWER_ROLES.contains(currentUser.role())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Chỉ quản trị viên được duyệt tài liệu.");
        }
    }

    private void requireAdmin() {
        if (!"ADMIN".equals(currentUser.role())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Chỉ quản trị viên được thay đổi tài liệu.");
        }
    }

    private static String cleanNote(String note, boolean required) {
        String clean = note == null ? "" : note.strip();
        if (required && clean.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Cần ghi lý do từ chối.");
        }
        return clean.length() > MAX_NOTE_CHARS ? clean.substring(0, MAX_NOTE_CHARS) : (clean.isEmpty() ? null : clean);
    }

    static DocumentGovernanceDto governance(DocumentEntity document) {
        return new DocumentGovernanceDto(document.getAuthority(), document.getDomain(), document.getSensitivity(),
                document.getOwnerEmail(), document.getLifecycleStatus(), document.getNextReviewDate());
    }
}
