package com.tho.enterpriseai.document;

import com.tho.enterpriseai.config.ServiceClients;
import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Every change to what the assistant may cite goes through here, so this is
 * also where {@code document.index-changed} is announced: assistant-service
 * drops its cached answers on it (ADR 0007, ADR 0015).
 */
@Service
public class AiIngestClient {

    private static final Logger logger = LoggerFactory.getLogger(AiIngestClient.class);
    private static final int BATCH_SIZE = 32;

    private final RestClient client;
    private final EventPublisher events;

    public AiIngestClient(
            ServiceClients clients,
            @Value("${app.ai-service-url}") String baseUrl,
            @Value("${app.ai-read-timeout-ms:600000}") int readTimeoutMs,
            EventPublisher events
    ) {
        this.events = events;
        this.client = clients.to(baseUrl, Duration.ofSeconds(10), Duration.ofMillis(readTimeoutMs));
    }

    public void deleteDocumentVectors(String documentId) {
        client.delete()
                .uri("/api/v1/ingest/documents/{documentId}", documentId)
                .retrieve()
                .toBodilessEntity();
        indexChanged(UUID.fromString(documentId), "vectors-deleted");
    }

    public void deleteVersionVectors(UUID documentId, UUID versionId) {
        client.delete()
                .uri("/api/v1/ingest/documents/{documentId}?version_id={v}", documentId, versionId)
                .retrieve()
                .toBodilessEntity();
        indexChanged(documentId, "version-vectors-deleted");
    }

    public void ingest(
            DocumentEntity document,
            DocumentVersionEntity version,
            List<DocumentChunkEntity> chunks
    ) {
        for (int start = 0; start < chunks.size(); start += BATCH_SIZE) {
            int end = Math.min(start + BATCH_SIZE, chunks.size());
            List<Map<String, Object>> payload = new ArrayList<>(end - start);
            for (DocumentChunkEntity chunk : chunks.subList(start, end)) {
                Map<String, Object> metadata = new LinkedHashMap<>();
                metadata.put("document_id", document.getId().toString());
                metadata.put("document_code", document.getDocumentCode());
                metadata.put("title", document.getTitle());
                metadata.put("document_type", document.getCategory());
                metadata.put("version_id", version.getId().toString());
                metadata.put("version_number", version.getVersionNumber());
                metadata.put("allowed_roles", document.allowedRoleList());
                // Governance labels (ADR 0003): filters, LLM policy and source badges.
                metadata.put("authority", document.getAuthority());
                metadata.put("domain", document.getDomain());
                metadata.put("sensitivity", document.getSensitivity());
                // ADR 0006: pages exist only in PDF; other formats cite by section.
                metadata.put("file_format", fileFormat(version));
                metadata.put("page_start", chunk.getPageStart());
                metadata.put("page_end", chunk.getPageEnd());
                metadata.put("chunk_index", chunk.getChunkIndex());
                metadata.put("section_path", chunk.sections());
                addRelation(metadata, version);

                Map<String, Object> item = new LinkedHashMap<>();
                item.put("chunk_id", chunk.getChunkId());
                item.put("content", chunk.getContent());
                item.put("metadata", metadata);
                payload.add(item);
            }

            logger.info("Sending chunks {}-{} of {} to AI service", start + 1, end, chunks.size());
            client.post()
                    .uri("/api/v1/ingest")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(Map.of("chunks", payload))
                    .retrieve()
                    .toBodilessEntity();
        }
        indexChanged(document.getId(), "ingested");
    }

    /** What a person decided about this version (ADR 0021); 09_inference.cypher applies it. */
    private static void addRelation(Map<String, Object> metadata, DocumentVersionEntity version) {
        if (version.getRelation() == null) {
            return;
        }
        String key = switch (version.getRelation()) {
            case DocumentLabels.RELATION_NEW_VERSION -> "replaces";
            case DocumentLabels.RELATION_OLD_VERSION -> "replaced_by";
            case DocumentLabels.RELATION_AMENDS -> "amends";
            default -> null;
        };
        if (key != null) {
            metadata.put(key, version.getRelationTarget());
        }
        metadata.put("standalone", DocumentLabels.RELATION_NEW.equals(version.getRelation()));
        // Used only when the text carries no date of its own.
        if (version.getReviewedAt() != null && !DocumentLabels.RELATION_OLD_VERSION.equals(version.getRelation())) {
            metadata.put("declared_on", version.getReviewedAt().toLocalDate().toString());
        }
    }

    private void indexChanged(UUID documentId, String reason) {
        events.publish(Events.DOCUMENT_INDEX_CHANGED, new Events.DocumentIndexChanged(documentId, reason));
    }

    private static String fileFormat(DocumentVersionEntity version) {
        String path = version.getStoragePath();
        int dot = path == null ? -1 : path.lastIndexOf('.');
        return dot < 0 ? "pdf" : path.substring(dot + 1).toLowerCase(java.util.Locale.ROOT);
    }
}
