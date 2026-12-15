package com.tho.enterpriseai.gateway;

import io.micrometer.observation.ObservationRegistry;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.client.circuitbreaker.ReactiveCircuitBreaker;
import org.springframework.cloud.client.circuitbreaker.ReactiveCircuitBreakerFactory;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.http.server.reactive.ServerHttpResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.UUID;
import java.util.regex.Pattern;

/**
 * Runs before every route:
 * <ol>
 *   <li>gives the request an {@code X-Request-Id} (kept when the caller sent a
 *       sane one), passed to the service and returned to the caller;</li>
 *   <li>drops any {@code X-Internal-Token} a caller sent: only services hold it;</li>
 *   <li>when the request carries a token (the Authorization header, or the
 *       {@code token} query parameter of the notification WebSocket), asks
 *       identity-service whether the account may still use it, and relays a
 *       401/403 answer as is. The services then trust the token's claims.</li>
 * </ol>
 * Without a token the request goes on: each service answers 401 where it must.
 */
@Component
public class AccountCheckFilter implements GlobalFilter, Ordered {

    static final String REQUEST_ID = "X-Request-Id";
    static final String INTERNAL_TOKEN = "X-Internal-Token";
    private static final Pattern SAFE_ID = Pattern.compile("[A-Za-z0-9._-]{1,64}");
    private static final Logger logger = LoggerFactory.getLogger(AccountCheckFilter.class);
    private static final byte[] UNAVAILABLE = "{\"status\":503,\"message\":\"Dịch vụ xác thực tạm thời không phản hồi, vui lòng thử lại.\"}"
            .getBytes(StandardCharsets.UTF_8);

    private final WebClient identity;
    private final Duration timeout;
    private final ReactiveCircuitBreaker breaker;

    public AccountCheckFilter(
            ReactiveCircuitBreakerFactory<?, ?> breakers,
            ObservationRegistry observations,
            @Value("${gateway.identity-service-url}") String identityUrl,
            @Value("${gateway.internal-token}") String internalToken,
            @Value("${gateway.account-check-timeout:3s}") Duration timeout
    ) {
        this.identity = WebClient.builder()
                .baseUrl(identityUrl)
                .defaultHeader(INTERNAL_TOKEN, internalToken)
                .observationRegistry(observations)
                .build();
        this.timeout = timeout;
        this.breaker = breakers.create("account-check");
    }

    @Override
    public int getOrder() {
        return Ordered.HIGHEST_PRECEDENCE;
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        String requestId = requestId(exchange.getRequest());
        ServerHttpRequest request = exchange.getRequest().mutate()
                .headers(headers -> {
                    headers.remove(INTERNAL_TOKEN);
                    headers.set(REQUEST_ID, requestId);
                })
                .build();
        // Set just before the response goes out, replacing the copy the service echoes back.
        exchange.getResponse().beforeCommit(() -> {
            exchange.getResponse().getHeaders().set(REQUEST_ID, requestId);
            return Mono.empty();
        });
        ServerWebExchange forwarded = exchange.mutate().request(request).build();

        String path = request.getURI().getPath();
        String token = token(request, path);
        if (token == null || path.startsWith("/api/auth/")) {
            return chain.filter(forwarded);
        }
        Mono<Verdict> check = identity.get()
                .uri("/internal/auth/check")
                .header("X-Checked-Token", token)
                .header("X-Original-Path", path)
                .header(REQUEST_ID, requestId)
                .exchangeToMono(answer -> {
                    if (answer.statusCode().is2xxSuccessful()) {
                        return answer.releaseBody().then(Mono.just(Verdict.ALLOW));
                    }
                    if (answer.statusCode().value() == 401 || answer.statusCode().value() == 403) {
                        return answer.bodyToMono(byte[].class).defaultIfEmpty(new byte[0])
                                .map(body -> new Verdict(answer.statusCode(), body));
                    }
                    return answer.releaseBody().then(Mono.just(Verdict.UNAVAILABLE));
                })
                .timeout(timeout);
        // While identity-service is down the answer is 503 at once, not after the timeout each time.
        return breaker.run(check, unreachable -> {
            logger.warn("Account check failed for {} [{}]: {}", path, requestId, unreachable.toString());
            return Mono.just(Verdict.UNAVAILABLE);
        }).flatMap(verdict -> verdict.allowed()
                ? chain.filter(forwarded)
                : write(exchange.getResponse(), verdict.status(), verdict.body()));
    }

    private static String token(ServerHttpRequest request, String path) {
        String header = request.getHeaders().getFirst(HttpHeaders.AUTHORIZATION);
        if (header != null && header.startsWith("Bearer ")) {
            return header.substring(7);
        }
        if (path.startsWith("/ws/")) {
            String query = request.getQueryParams().getFirst("token");
            return query == null || query.isBlank() ? null : query;
        }
        return null;
    }

    private static String requestId(ServerHttpRequest request) {
        String supplied = request.getHeaders().getFirst(REQUEST_ID);
        return supplied != null && SAFE_ID.matcher(supplied).matches() ? supplied : UUID.randomUUID().toString();
    }

    private static Mono<Void> write(ServerHttpResponse response, HttpStatusCode status, byte[] body) {
        response.setStatusCode(status);
        response.getHeaders().setContentType(MediaType.APPLICATION_JSON);
        DataBuffer buffer = response.bufferFactory().wrap(body);
        return response.writeWith(Mono.just(buffer));
    }

    private record Verdict(HttpStatusCode status, byte[] body) {
        static final Verdict ALLOW = new Verdict(HttpStatus.OK, new byte[0]);
        static final Verdict UNAVAILABLE = new Verdict(HttpStatus.SERVICE_UNAVAILABLE, AccountCheckFilter.UNAVAILABLE);

        boolean allowed() {
            return this == ALLOW;
        }
    }
}
