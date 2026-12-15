package com.tho.enterpriseai.document;

import com.tho.enterpriseai.config.ServiceClients;
import com.tho.enterpriseai.document.dto.FieldSuggestionsDto;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.client.MultipartBodyBuilder;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.multipart.MultipartFile;

import java.time.Duration;

/**
 * Asks the AI service to read the opening of a file and propose the fields of the
 * upload form (POST /api/v1/suggest-fields, ADR 0022). The AI service sends the text
 * only to the providers allowed for the sensitivity. Without an answer the form is
 * filled by hand, so a failure is an empty proposal and never an error.
 */
@Service
public class AiFieldClient {

    private static final Logger logger = LoggerFactory.getLogger(AiFieldClient.class);

    private final RestClient client;

    public AiFieldClient(
            ServiceClients clients,
            @Value("${app.ai-service-url}") String baseUrl,
            // Under the web server's 60 s: a scan takes about 10 s to read, the model up to 25 s.
            @Value("${app.ai-fields-timeout-ms:50000}") int readTimeoutMs
    ) {
        this.client = clients.guarded("ai-service (fields)", baseUrl,
                Duration.ofSeconds(5), Duration.ofMillis(readTimeoutMs));
    }

    public FieldSuggestionsDto suggest(MultipartFile file, String extension, String sensitivity) {
        MultipartBodyBuilder body = new MultipartBodyBuilder();
        // The AI service needs the format only; the person's file name stays here.
        body.part("file", file.getResource()).filename("upload." + extension);
        body.part("sensitivity", sensitivity);
        try {
            FieldSuggestionsDto result = client.post()
                    .uri("/api/v1/suggest-fields")
                    .contentType(MediaType.MULTIPART_FORM_DATA)
                    .body(body.build())
                    .retrieve()
                    .body(FieldSuggestionsDto.class);
            return result == null || result.fields() == null ? FieldSuggestionsDto.none("failed") : result;
        } catch (RestClientException exception) {
            logger.warn("No proposals for an upload: {}", exception.getMessage());
            return FieldSuggestionsDto.none("failed");
        }
    }
}
