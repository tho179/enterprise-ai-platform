package com.tho.enterpriseai.ai;

import com.tho.enterpriseai.config.ServiceClients;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

import java.time.Duration;
import java.util.Map;

/**
 * The calls to ai-service a person is waiting for: chat, search, ticket
 * classification and suggestions. Behind a circuit breaker, so while ai-service
 * is down the caller is told at once instead of after a timeout.
 */
@Service
@ConditionalOnProperty("app.ai-service-url")
public class AiGatewayClient {

    private static final ParameterizedTypeReference<Map<String, Object>> JSON =
            new ParameterizedTypeReference<>() {
            };

    private final RestClient client;

    public AiGatewayClient(
            ServiceClients clients,
            @Value("${app.ai-service-url}") String baseUrl,
            @Value("${app.ai-chat-timeout-ms:180000}") int readTimeoutMs
    ) {
        this.client = clients.guarded("ai-service", baseUrl, Duration.ofSeconds(5), Duration.ofMillis(readTimeoutMs));
    }

    public Map<String, Object> post(String path, Map<String, Object> body) {
        return client.post()
                .uri(path)
                .contentType(MediaType.APPLICATION_JSON)
                .body(body)
                .retrieve()
                .body(JSON);
    }

    public Map<String, Object> get(String path) {
        return client.get().uri(path).retrieve().body(JSON);
    }
}
