package com.tho.enterpriseai.document;

import com.tho.enterpriseai.config.ServiceClients;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

import java.time.Duration;
import java.util.List;
import java.util.Map;

/**
 * Asks the AI service how an uploaded text relates to the knowledge base
 * (POST /api/v1/compare, ADR 0021). Text measurements only, no language model.
 */
@Service
public class AiCompareClient {

    private final RestClient client;

    public AiCompareClient(
            ServiceClients clients,
            @Value("${app.ai-service-url}") String baseUrl,
            @Value("${app.ai-compare-timeout-ms:60000}") int readTimeoutMs
    ) {
        this.client = clients.to(baseUrl, Duration.ofSeconds(10), Duration.ofMillis(readTimeoutMs));
    }

    /**
     * @param pending     other versions waiting for a reviewer, which the knowledge base does not hold yet
     * @param nextVersion the document already has a published version
     * @param targetId    show the changes against this document; null for the suggested one
     */
    public Comparison compare(Text text, List<Text> pending, boolean nextVersion, String targetId) {
        Request body = new Request(text.documentId(), text.title(), text.allowedRoles(), text.chunks(),
                pending, nextVersion, targetId);
        Comparison result = client.post()
                .uri("/api/v1/compare")
                .contentType(MediaType.APPLICATION_JSON)
                .body(body)
                .retrieve()
                .body(Comparison.class);
        if (result == null || result.verdict() == null) {
            throw new IllegalStateException("AI service không trả về kết quả so sánh.");
        }
        return result;
    }

    record Request(String documentId, String title, List<String> allowedRoles, List<Passage> chunks,
                   List<Text> pending, boolean nextVersion, String targetId) {
    }

    /** One document as text: what the AI service compares. */
    public record Text(String documentId, String title, List<String> allowedRoles, List<Passage> chunks) {

        static Text of(DocumentEntity document, List<DocumentChunkEntity> chunks) {
            return new Text(document.getId().toString(), document.getTitle(), document.allowedRoleList(),
                    chunks.stream().map(chunk -> new Passage(chunk.getContent(), chunk.sections())).toList());
        }
    }

    public record Passage(String content, List<String> sectionPath) {
    }

    /** Names documents whoever may read them: DocumentComparisonService hides what the viewer may not see. */
    public record Comparison(
            String verdict,
            String targetId,
            String targetTitle,
            List<String> reasons,
            List<List<String>> reasonRoles,
            List<String> warnings,
            List<Candidate> candidates,
            List<AmendedArticle> amendedArticles,
            Changes changes,
            int comparedWith
    ) {
    }

    public record Candidate(
            String documentId,
            String title,
            /** upload, pdf or web; "pending" is another version waiting for a reviewer. */
            String sourceType,
            double overlap,
            boolean inForce,
            String replacedBy,
            List<String> replacedByRoles,
            List<String> allowedRoles
    ) {
    }

    /** action: sua_doi, bo_sung or bai_bo. */
    public record AmendedArticle(String article, List<String> clauses, String action) {
    }

    public record Changes(
            String targetId,
            String targetTitle,
            /** False when one of the texts has no articles or headings: it is compared as a whole. */
            boolean byArticle,
            /** The text is an amendment: only the clauses it names are listed, the rest of the base stands. */
            Boolean amendment,
            List<Map<String, Object>> added,
            List<Map<String, Object>> changed,
            List<Map<String, Object>> removed,
            int addedCount,
            int changedCount,
            int removedCount,
            int unchangedCount
    ) {
    }
}
