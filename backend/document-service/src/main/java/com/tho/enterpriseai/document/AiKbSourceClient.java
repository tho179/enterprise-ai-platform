package com.tho.enterpriseai.document;

import com.tho.enterpriseai.config.ServiceClients;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.util.UriBuilder;

import java.net.URI;
import java.time.Duration;
import java.util.List;

/**
 * The original PDF of a KB1 citation, and the words of the passage's pages
 * (GET /api/v1/kb-sources/{chunkId}). KB1 PDFs were loaded straight into the
 * knowledge graph, so document-service holds neither the file nor word boxes.
 * The AI service applies the same role filter as when it answered: a passage the
 * roles may not read is "not found".
 */
@Service
public class AiKbSourceClient {

    private final RestClient client;

    public AiKbSourceClient(
            ServiceClients clients,
            @Value("${app.ai-service-url}") String baseUrl,
            @Value("${app.ai-kb-source-timeout-ms:120000}") int readTimeoutMs
    ) {
        this.client = clients.to(baseUrl, Duration.ofSeconds(10), Duration.ofMillis(readTimeoutMs));
    }

    /** @param roles the roles the reader may read as; null for an administrator (no filter) */
    public KbSource source(String chunkId, List<String> roles) {
        return call(() -> client.get()
                .uri(builder -> uri(builder, "/api/v1/kb-sources/{chunkId}", chunkId, roles))
                .retrieve()
                .body(KbSource.class));
    }

    /** @param roles as for {@link #source} */
    public byte[] file(String chunkId, List<String> roles) {
        return call(() -> client.get()
                .uri(builder -> uri(builder, "/api/v1/kb-sources/{chunkId}/file", chunkId, roles))
                .retrieve()
                .body(byte[].class));
    }

    private static URI uri(UriBuilder builder, String path, String chunkId, List<String> roles) {
        builder.path(path);
        if (roles != null) {
            builder.queryParam("roles", roles.toArray());
        }
        return builder.build(chunkId);
    }

    private static <T> T call(java.util.function.Supplier<T> request) {
        try {
            T body = request.get();
            if (body == null) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "AI service không trả về nguồn trích dẫn.");
            }
            return body;
        } catch (ResourceAccessException exception) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Không kết nối được AI service để mở nguồn trích dẫn.", exception);
        } catch (RestClientResponseException exception) {
            if (exception.getStatusCode().value() == 404) {
                throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy nguồn của trích dẫn này.");
            }
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                    "AI service trả lỗi HTTP " + exception.getStatusCode().value() + " khi mở nguồn trích dẫn.",
                    exception);
        }
    }

    public record KbSource(
            String chunkId,
            String title,
            String fileName,
            int pageStart,
            int pageEnd,
            String content,
            List<AiParseClient.ParseResponse.Page> pages
    ) {
    }
}
