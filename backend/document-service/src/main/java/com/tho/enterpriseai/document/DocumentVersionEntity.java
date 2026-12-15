package com.tho.enterpriseai.document;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "document_versions", indexes = {
        @Index(name = "idx_versions_document", columnList = "document_id"),
        @Index(name = "idx_versions_current", columnList = "document_id,is_current")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class DocumentVersionEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "document_id", nullable = false)
    private UUID documentId;

    @Column(name = "version_number", nullable = false)
    private int versionNumber;

    @Column(nullable = false, length = 32)
    private String status;

    @Column(name = "chunk_count", nullable = false)
    private int chunkCount;

    @Column(name = "page_count", nullable = false)
    private int pageCount;

    @Column(name = "is_current", nullable = false)
    private boolean current;

    @Column(name = "file_hash", nullable = false, length = 64)
    private String fileHash;

    @Column(name = "file_name", nullable = false)
    private String fileName;

    @Column(name = "storage_path", nullable = false, length = 1024)
    private String storagePath;

    @Column(name = "created_by", nullable = false)
    private String createdBy;

    /** Account that uploaded this version (V3); empty for versions uploaded before it. */
    @Column(name = "created_by_id")
    private UUID createdById;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    @Column(name = "error_message", length = 2000)
    private String errorMessage;

    // ------------------------------------------------------------- review (V7)

    /** PENDING_REVIEW until a reviewer approves; only APPROVED versions reach the AI stores. */
    @Builder.Default
    @Column(name = "review_status", nullable = false, length = 16)
    private String reviewStatus = DocumentLabels.REVIEW_PENDING;

    @Column(name = "reviewed_by")
    private String reviewedBy;

    @Column(name = "reviewed_at")
    private LocalDateTime reviewedAt;

    @Column(name = "review_note", length = 1000)
    private String reviewNote;

    // --------------------------------------------- comparison at upload (V4, ADR 0021)

    /** What the AI service measured (AiCompareClient.Comparison as JSON); null when it could not. */
    @Column(columnDefinition = "text")
    private String comparison;

    /** The verdict inside {@link #comparison}: DUPLICATE, NEW_VERSION, OLD_VERSION, AMENDS, UNSURE or NEW. */
    @Column(name = "comparison_verdict", length = 16)
    private String comparisonVerdict;

    @Column(name = "compared_at")
    private LocalDateTime comparedAt;

    /** What a person decided (DocumentLabels.RELATIONS); null until someone chooses. */
    @Column(length = 16)
    private String relation;

    /** Document of the knowledge base the relation points at; not always one of this service. */
    @Column(name = "relation_target", length = 64)
    private String relationTarget;

    @Column(name = "relation_target_title")
    private String relationTargetTitle;

    @Column(name = "relation_by")
    private String relationBy;

    @Column(name = "relation_at")
    private LocalDateTime relationAt;

    public boolean isApproved() {
        return DocumentLabels.REVIEW_APPROVED.equals(reviewStatus);
    }
}
