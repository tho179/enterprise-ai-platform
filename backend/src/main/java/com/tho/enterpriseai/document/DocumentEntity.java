package com.tho.enterpriseai.document;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "documents", uniqueConstraints = {
        @UniqueConstraint(name = "uk_documents_code", columnNames = "document_code")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class DocumentEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "document_code", nullable = false, length = 64)
    private String documentCode;

    @Column(nullable = false)
    private String title;

    @Column(nullable = false, length = 64)
    private String category;

    /** Comma-separated roles allowed to read this document; "*" means everyone. */
    @Builder.Default
    @Column(name = "allowed_roles", nullable = false)
    private String allowedRoles = "*";

    public java.util.List<String> allowedRoleList() {
        return java.util.Arrays.stream(allowedRoles.split(","))
                .map(String::trim)
                .filter(role -> !role.isEmpty())
                .toList();
    }

    @Column(name = "created_by", nullable = false)
    private String createdBy;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at", nullable = false)
    private LocalDateTime updatedAt;

    // ------------------------------------------------ governance (V7, DocumentLabels)

    /** How binding the document is: noi_bo_bat_buoc, noi_bo_huong_dan, tham_khao_ngoai. */
    @Builder.Default
    @Column(nullable = false, length = 32)
    private String authority = DocumentLabels.AUTHORITY_BINDING;

    @Builder.Default
    @Column(nullable = false, length = 32)
    private String domain = DocumentLabels.DOMAIN_GENERAL;

    /** Which LLM providers may read it (ai-service app/llm_policy.py): mat, noi_bo, cong_khai. */
    @Builder.Default
    @Column(nullable = false, length = 16)
    private String sensitivity = DocumentLabels.SENSITIVITY_INTERNAL;

    /** Who answers for the content and its periodic review. */
    @Column(name = "owner_email")
    private String ownerEmail;

    /** ACTIVE, or RETIRED: kept for the record, removed from the AI stores. */
    @Builder.Default
    @Column(name = "lifecycle_status", nullable = false, length = 16)
    private String lifecycleStatus = DocumentLabels.ACTIVE;

    @Column(name = "next_review_date")
    private java.time.LocalDate nextReviewDate;

    public boolean isRetired() {
        return DocumentLabels.RETIRED.equals(lifecycleStatus);
    }
}
