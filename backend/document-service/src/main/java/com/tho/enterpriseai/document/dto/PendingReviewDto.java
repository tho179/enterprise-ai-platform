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
        /** Account of the uploader; null for versions uploaded before it was kept. */
        UUID uploadedById,
        LocalDateTime uploadedAt,
        /** Comparison with the knowledge base and what was decided about it (ADR 0021); null when none. */
        String comparisonVerdict,
        String relation,
        DocumentGovernanceDto governance
) {
}
