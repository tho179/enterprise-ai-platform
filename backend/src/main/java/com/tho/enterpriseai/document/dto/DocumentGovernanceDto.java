package com.tho.enterpriseai.document.dto;

import java.time.LocalDate;

/** Labels and lifecycle of a document (see DocumentLabels). */
public record DocumentGovernanceDto(
        String authority,
        String domain,
        String sensitivity,
        String ownerEmail,
        String lifecycleStatus,
        LocalDate nextReviewDate
) {
}
