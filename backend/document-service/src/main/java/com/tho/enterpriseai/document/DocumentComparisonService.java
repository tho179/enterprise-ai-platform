package com.tho.enterpriseai.document;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.document.AiCompareClient.Candidate;
import com.tho.enterpriseai.document.AiCompareClient.Comparison;
import com.tho.enterpriseai.document.dto.ReplacementDto;
import com.tho.enterpriseai.document.dto.VersionComparisonDto;
import com.tho.enterpriseai.security.CurrentUser;
import com.tho.enterpriseai.security.Roles;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import tools.jackson.databind.ObjectMapper;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

/**
 * Compares each uploaded version with what the knowledge base already holds and
 * keeps what a person decided about it (ADR 0021).
 *
 * <ul>
 *   <li>The comparison is a suggestion: nothing is replaced before an
 *       administrator approves the version.</li>
 *   <li>When it finds a relation, the uploader or an administrator has to settle
 *       it; {@link #requireSettled} holds the approval until then.</li>
 *   <li>A viewer who may not read a matching document learns only that there is one.</li>
 * </ul>
 */
@Service
public class DocumentComparisonService {

    private static final Logger logger = LoggerFactory.getLogger(DocumentComparisonService.class);
    private static final String PENDING_SOURCE = "pending";
    private static final List<String> REVIEWERS = List.of("MANAGER", "ADMIN");

    private final DocumentRepository documentRepository;
    private final DocumentVersionRepository versionRepository;
    private final DocumentChunkRepository chunkRepository;
    private final AiCompareClient client;
    private final ObjectMapper json;
    private final CurrentUser currentUser;

    public DocumentComparisonService(
            DocumentRepository documentRepository,
            DocumentVersionRepository versionRepository,
            DocumentChunkRepository chunkRepository,
            AiCompareClient client,
            ObjectMapper json,
            CurrentUser currentUser
    ) {
        this.documentRepository = documentRepository;
        this.versionRepository = versionRepository;
        this.chunkRepository = chunkRepository;
        this.client = client;
        this.json = json;
        this.currentUser = currentUser;
    }

    // -------------------------------------------------------------- measuring

    /**
     * Compare a processed version and keep the result. Best effort: the upload has
     * succeeded, and without a result the approval asks for one.
     */
    public boolean compare(DocumentEntity document, DocumentVersionEntity version) {
        try {
            store(document, version, measure(document, version, null));
            return true;
        } catch (RuntimeException exception) {
            logger.warn("Version {} could not be compared with the knowledge base: {}",
                    version.getId(), exception.getMessage());
            return false;
        }
    }

    private Comparison measure(DocumentEntity document, DocumentVersionEntity version, String targetId) {
        List<DocumentChunkEntity> chunks = chunkRepository.findByVersionIdOrderByChunkIndexAsc(version.getId());
        List<AiCompareClient.Text> pending = versionRepository
                .findByReviewStatusOrderByCreatedAtAsc(DocumentLabels.REVIEW_PENDING).stream()
                .filter(other -> !other.getDocumentId().equals(document.getId()) && "INGESTED".equals(other.getStatus()))
                .flatMap(other -> documentRepository.findById(other.getDocumentId()).stream()
                        .filter(owner -> !owner.isRetired())
                        .map(owner -> AiCompareClient.Text.of(
                                owner, chunkRepository.findByVersionIdOrderByChunkIndexAsc(other.getId()))))
                .filter(text -> !text.chunks().isEmpty())
                .toList();
        return client.compare(AiCompareClient.Text.of(document, chunks), pending, hasPublishedVersion(version), targetId);
    }

    /** Keep a new result; a choice made on the previous one stands only while it still fits. */
    private void store(DocumentEntity document, DocumentVersionEntity version, Comparison result) {
        boolean sameResult = version.getComparisonVerdict() == null
                || (version.getComparisonVerdict().equals(result.verdict())
                        && Objects.equals(read(version).map(Comparison::targetId).orElse(null), result.targetId()));
        version.setComparison(json.writeValueAsString(result));
        version.setComparisonVerdict(result.verdict());
        version.setComparedAt(LocalDateTime.now());
        if (version.getRelation() != null && !hasPublishedVersion(version)
                && (!sameResult || refusal(document, result, version.getRelation(), version.getRelationTarget()).isPresent())) {
            setRelation(version, null, null, null, null);
        }
        versionRepository.save(version);
    }

    private Optional<Comparison> read(DocumentVersionEntity version) {
        return version.getComparison() == null ? Optional.empty()
                : Optional.of(json.readValue(version.getComparison(), Comparison.class));
    }

    // --------------------------------------------------------------- deciding

    public VersionComparisonDto get(UUID versionId) {
        DocumentVersionEntity version = visibleVersion(versionId);
        return toDto(version, read(version).orElse(null));
    }

    public VersionComparisonDto compareAgain(UUID versionId) {
        DocumentVersionEntity version = openVersion(versionId);
        if (!compare(document(version), version)) {
            throw ApiException.conflict("COMPARISON_FAILED",
                    "Chưa so sánh được với kho tri thức. Kiểm tra dịch vụ AI rồi thử lại.");
        }
        return get(versionId);
    }

    public VersionComparisonDto choose(UUID versionId, String relation, String targetId) {
        DocumentVersionEntity version = openVersion(versionId);
        DocumentEntity document = document(version);
        if (relation == null || !DocumentLabels.RELATIONS.contains(relation)) {
            throw ApiException.badRequest("RELATION_UNKNOWN", "Lựa chọn không hợp lệ.");
        }
        if (read(version).filter(this::targetHidden).isPresent()) {
            throw ApiException.forbidden("Có tài liệu gần giống mà bạn không có quyền xem; quản trị viên sẽ quyết định.");
        }
        if (DocumentLabels.RELATION_NEW.equals(relation)) {
            setRelation(version, relation, null, null, currentUser.fullName());
            versionRepository.save(version);
            return get(versionId);
        }

        Comparison comparison = read(version).orElseThrow(() -> ApiException.conflict("COMPARISON_MISSING",
                "Chưa có kết quả so sánh. Bấm “So sánh lại” rồi chọn."));
        Candidate target = candidate(comparison, targetId).filter(this::mayRead)
                .orElseThrow(() -> ApiException.badRequest("RELATION_TARGET", "Hãy chọn một tài liệu trong danh sách gần giống."));
        refusal(document, comparison, relation, targetId).ifPresent(message -> {
            throw ApiException.conflict("RELATION_TARGET", message);
        });
        // The table of changes follows the chosen document.
        if (!DocumentLabels.RELATION_DUPLICATE.equals(relation)
                && (comparison.changes() == null || !targetId.equals(comparison.changes().targetId()))) {
            try {
                version.setComparison(json.writeValueAsString(measure(document, version, targetId)));
            } catch (RuntimeException exception) {
                logger.warn("No table of changes for version {}: {}", versionId, exception.getMessage());
            }
        }
        setRelation(version, relation, targetId, target.title(), currentUser.fullName());
        if (DocumentLabels.RELATION_DUPLICATE.equals(relation)) {
            // Nothing to review: the knowledge base already has this text.
            version.setReviewStatus(DocumentLabels.REVIEW_REJECTED);
            version.setReviewedBy(currentUser.fullName());
            version.setReviewedAt(LocalDateTime.now());
            version.setReviewNote("Trùng với “" + target.title() + "”.");
        }
        versionRepository.save(version);
        logger.info("Version {} is {} {} according to {}", versionId, relation, targetId, currentUser.email());
        return get(versionId);
    }

    /**
     * Before approval: the version has been compared with what is published now,
     * and a relation that was found has been settled by a person.
     */
    public void requireSettled(DocumentEntity document, DocumentVersionEntity version) {
        if (hasPublishedVersion(version)) {
            return;  // its place among the other documents was settled with the first version
        }
        if (version.getComparedAt() == null || versionRepository.existsByReviewStatusAndReviewedAtAfter(
                DocumentLabels.REVIEW_APPROVED, version.getComparedAt())) {
            compare(document, version);
        }
        if (version.getRelation() != null) {
            return;
        }
        if (version.getComparisonVerdict() == null) {
            throw ApiException.conflict("COMPARISON_MISSING",
                    "Chưa so sánh được với kho tri thức. Kiểm tra dịch vụ AI rồi bấm “So sánh lại”, hoặc chọn “Tài liệu riêng”.");
        }
        if (!DocumentLabels.RELATION_NEW.equals(version.getComparisonVerdict())) {
            throw ApiException.conflict("COMPARISON_CHOICE",
                    "Tài liệu này giống một tài liệu đã có. Hãy xem kết quả so sánh và chọn trước khi duyệt.");
        }
    }

    /**
     * The newer edition of a document, as a person declared it: another document
     * published as "new edition of this one", or this one published as "old edition of".
     * Null when there is none; it disappears again when the newer one is removed.
     */
    public ReplacementDto replacement(DocumentEntity document) {
        Optional<DocumentEntity> newer = replacementOf(document.getId().toString(), document.getId());
        if (newer.isPresent()) {
            return visible(newer.get());
        }
        DocumentVersionEntity own = versionRepository.findByDocumentIdAndCurrentTrue(document.getId())
                .filter(version -> version.isApproved()
                        && DocumentLabels.RELATION_OLD_VERSION.equals(version.getRelation()))
                .orElse(null);
        if (own == null) {
            return null;
        }
        Optional<UUID> id = asId(own.getRelationTarget());
        if (id.isEmpty()) {
            return new ReplacementDto(null, own.getRelationTargetTitle());  // a PDF or web source, open to all
        }
        return documentRepository.findById(id.get()).filter(target -> !target.isRetired()).map(this::visible).orElse(null);
    }

    private ReplacementDto visible(DocumentEntity document) {
        return mayRead(document.allowedRoleList()) ? new ReplacementDto(document.getId(), document.getTitle())
                : new ReplacementDto(null, null);
    }

    private Optional<DocumentEntity> replacementOf(String targetId, UUID exceptDocument) {
        return versionRepository.findByRelationAndRelationTargetAndCurrentTrueAndReviewStatus(
                        DocumentLabels.RELATION_NEW_VERSION, targetId, DocumentLabels.REVIEW_APPROVED).stream()
                .filter(version -> !version.getDocumentId().equals(exceptDocument))
                .flatMap(version -> documentRepository.findById(version.getDocumentId()).stream())
                .filter(newer -> !newer.isRetired())
                .findFirst();
    }

    /** Why this relation cannot be chosen; empty when it can. */
    private Optional<String> refusal(DocumentEntity document, Comparison comparison, String relation, String targetId) {
        if (DocumentLabels.RELATION_NEW.equals(relation)) {
            return Optional.empty();
        }
        Candidate target = candidate(comparison, targetId).orElse(null);
        if (target == null) {
            return Optional.of("Tài liệu được chọn không còn trong danh sách gần giống. Hãy chọn lại.");
        }
        if (DocumentLabels.RELATION_DUPLICATE.equals(relation)) {
            return Optional.empty();
        }
        if (PENDING_SOURCE.equals(target.sourceType())) {
            return Optional.of("“" + target.title() + "” còn chờ duyệt. Hãy duyệt hoặc từ chối bản đó trước.");
        }
        if (!target.inForce() || replacementOf(targetId, document.getId()).isPresent()) {
            return Optional.of("“" + target.title() + "” đã được thay bằng bản mới hơn. Hãy chọn bản đang dùng.");
        }
        return Optional.empty();
    }

    private static Optional<Candidate> candidate(Comparison comparison, String targetId) {
        return comparison.candidates().stream()
                .filter(item -> item.documentId().equals(targetId))
                .findFirst();
    }

    private static void setRelation(DocumentVersionEntity version, String relation, String target, String title, String by) {
        version.setRelation(relation);
        version.setRelationTarget(target);
        version.setRelationTargetTitle(title == null || title.length() <= 255 ? title : title.substring(0, 255));
        version.setRelationBy(by);
        version.setRelationAt(relation == null ? null : LocalDateTime.now());
    }

    // ----------------------------------------------------------------- access

    private DocumentVersionEntity visibleVersion(UUID versionId) {
        return versionRepository.findById(versionId)
                .filter(version -> uploader(version) || (REVIEWERS.contains(currentUser.role())
                        && Roles.mayRead(currentUser.role(), document(version).allowedRoleList())))
                .orElseThrow(() -> ApiException.notFound("Không tìm thấy phiên bản."));
    }

    /** A processed version still waiting for a reviewer, which the caller may decide about. */
    private DocumentVersionEntity openVersion(UUID versionId) {
        DocumentVersionEntity version = visibleVersion(versionId);
        if (!mayDecide(version)) {
            throw ApiException.forbidden("Chỉ người tải lên hoặc quản trị viên mới chọn được.");
        }
        if (!isOpen(version)) {
            throw ApiException.conflict("VERSION_SETTLED", "Phiên bản này không còn chờ duyệt.");
        }
        return version;
    }

    private boolean mayDecide(DocumentVersionEntity version) {
        return uploader(version) || Roles.ADMIN.equals(currentUser.role());
    }

    private static boolean isOpen(DocumentVersionEntity version) {
        return DocumentLabels.REVIEW_PENDING.equals(version.getReviewStatus()) && "INGESTED".equals(version.getStatus());
    }

    private boolean uploader(DocumentVersionEntity version) {
        return version.getCreatedById() != null && version.getCreatedById().equals(currentUser.id());
    }

    private DocumentEntity document(DocumentVersionEntity version) {
        return documentRepository.findById(version.getDocumentId())
                .orElseThrow(() -> ApiException.notFound("Không tìm thấy tài liệu."));
    }

    /** Another version of this document is already answering questions. */
    private boolean hasPublishedVersion(DocumentVersionEntity version) {
        return versionRepository.findByDocumentId(version.getDocumentId()).stream()
                .anyMatch(other -> !other.getId().equals(version.getId()) && other.isCurrent() && other.isApproved());
    }

    private boolean targetHidden(Comparison comparison) {
        return comparison.targetId() != null
                && candidate(comparison, comparison.targetId()).filter(this::mayRead).isEmpty();
    }

    private boolean mayRead(Candidate candidate) {
        // A version nobody approved yet is for the people who review.
        return mayRead(candidate.allowedRoles())
                && (!PENDING_SOURCE.equals(candidate.sourceType()) || REVIEWERS.contains(currentUser.role()));
    }

    private boolean mayRead(List<String> roles) {
        return Roles.mayRead(currentUser.role(), roles == null ? List.of() : roles);
    }

    private static Optional<UUID> asId(String value) {
        try {
            return Optional.of(UUID.fromString(value));
        } catch (RuntimeException notOneOfOurs) {
            return Optional.empty();  // a document of the PDF or web source
        }
    }

    private VersionComparisonDto toDto(DocumentVersionEntity version, Comparison found) {
        boolean settledBefore = hasPublishedVersion(version);
        boolean needsChoice = isOpen(version) && !settledBefore && version.getRelation() == null
                && !DocumentLabels.RELATION_NEW.equals(version.getComparisonVerdict());
        boolean mayChoose = isOpen(version) && !settledBefore && mayDecide(version);
        if (found == null) {
            return new VersionComparisonDto(version.getId(), null, null, null, null, List.of(), List.of(), List.of(),
                    List.of(), null, 0, false, version.getRelation(), null, null, version.getRelationBy(),
                    version.getRelationAt(), mayChoose, needsChoice);
        }
        List<VersionComparisonDto.Candidate> candidates = found.candidates().stream()
                .filter(this::mayRead)
                .map(item -> new VersionComparisonDto.Candidate(item.documentId(), item.title(), item.sourceType(),
                        item.overlap(), item.inForce(), mayRead(item.replacedByRoles()) ? item.replacedBy() : null))
                .toList();
        boolean targetHidden = targetHidden(found);
        boolean reasonsHidden = targetHidden || !found.reasonRoles().stream().allMatch(this::mayRead)
                // Only reviewers may hear of a version that waits for review.
                || (candidates.size() < found.candidates().size() && !REVIEWERS.contains(currentUser.role()));
        boolean changesHidden = found.changes() != null
                && !found.changes().targetId().equals(version.getDocumentId().toString())
                && candidates.stream().noneMatch(item -> item.documentId().equals(found.changes().targetId()));
        boolean choiceHidden = version.getRelationTarget() != null
                && candidates.stream().noneMatch(item -> item.documentId().equals(version.getRelationTarget()));
        return new VersionComparisonDto(
                version.getId(),
                version.getComparedAt(),
                found.verdict(),
                targetHidden ? null : found.targetId(),
                targetHidden ? null : found.targetTitle(),
                reasonsHidden ? List.of("Có tài liệu gần giống mà bạn không có quyền xem. Quản trị viên sẽ quyết định khi duyệt.")
                        : found.reasons(),
                found.warnings(),
                candidates,
                targetHidden ? List.of() : found.amendedArticles(),
                changesHidden ? null : found.changes(),
                found.comparedWith(),
                targetHidden,
                version.getRelation(),
                choiceHidden ? null : version.getRelationTarget(),
                choiceHidden ? null : version.getRelationTargetTitle(),
                version.getRelationBy(),
                version.getRelationAt(),
                mayChoose && !targetHidden,
                needsChoice);
    }
}
