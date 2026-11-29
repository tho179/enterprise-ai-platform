package com.tho.enterpriseai.document.dto;

import java.time.LocalDateTime;
import java.util.UUID;

/** A processed version waiting for a reviewer (DocumentReviewService). */
public record PendingReviewDto(
        UUID documentId,
        String documentCode,
        String title,
        UUID versionId,
        int versionNumber,
        int chunkCount,
        int pageCount,
        String uploadedBy,
        LocalDateTime uploadedAt,
        DocumentGovernanceDto governance
) {
}
