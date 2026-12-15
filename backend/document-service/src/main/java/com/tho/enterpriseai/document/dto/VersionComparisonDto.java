package com.tho.enterpriseai.document.dto;

import com.tho.enterpriseai.document.AiCompareClient;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

/** What an uploaded version turned out to be, as far as the viewer may know (ADR 0021). */
public record VersionComparisonDto(
        UUID versionId,
        /** Null: not compared yet (an older version, or the AI service was unreachable). */
        LocalDateTime comparedAt,
        String verdict,
        String targetId,
        String targetTitle,
        List<String> reasons,
        List<String> warnings,
        List<Candidate> candidates,
        List<AiCompareClient.AmendedArticle> amendedArticles,
        AiCompareClient.Changes changes,
        int comparedWith,
        /** The result concerns a document the viewer may not read; an administrator decides. */
        boolean restricted,
        String relation,
        String relationTargetId,
        String relationTargetTitle,
        String relationBy,
        LocalDateTime relationAt,
        /** The viewer may choose, and approval waits for that choice. */
        boolean mayChoose,
        boolean needsChoice
) {
    public record Candidate(
            String documentId,
            String title,
            String sourceType,
            double overlap,
            boolean inForce,
            String replacedBy
    ) {
    }
}
