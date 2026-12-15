package com.tho.enterpriseai.gateway;

import com.sun.net.httpserver.HttpServer;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import io.github.resilience4j.timelimiter.TimeLimiterRegistry;
import io.micrometer.observation.ObservationRegistry;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.cloud.circuitbreaker.resilience4j.ReactiveResilience4JCircuitBreakerFactory;
import org.springframework.cloud.circuitbreaker.resilience4j.Resilience4JConfigurationProperties;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.http.HttpStatus;
import org.springframework.mock.http.server.reactive.MockServerHttpRequest;
import org.springframework.mock.web.server.MockServerWebExchange;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The gateway asks identity-service about every token and relays its refusal as is. */
class AccountCheckFilterTest {

    private HttpServer identity;
    /** What the fake identity-service answers: status, then body. */
    private volatile int answerStatus = 204;
    private volatile String answerBody = "";
    private final AtomicReference<String> checkedPath = new AtomicReference<>();
    private final AtomicReference<String> internalToken = new AtomicReference<>();
    private AccountCheckFilter filter;

    /** The route behind the filter; records the request it was given. */
    private final AtomicReference<ServerWebExchange> forwarded = new AtomicReference<>();
    private final GatewayFilterChain chain = exchange -> {
        forwarded.set(exchange);
        return Mono.empty();
    };

    @BeforeEach
    void startIdentity() throws IOException {
        identity = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        identity.createContext("/internal/auth/check", exchange -> {
            checkedPath.set(exchange.getRequestHeaders().getFirst("X-Original-Path"));
            internalToken.set(exchange.getRequestHeaders().getFirst("X-Internal-Token"));
            byte[] body = answerBody.getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(answerStatus, body.length == 0 ? -1 : body.length);
            if (body.length > 0) {
                exchange.getResponseBody().write(body);
            }
            exchange.close();
        });
        identity.start();
        filter = new AccountCheckFilter(breakers(), ObservationRegistry.NOOP, "http://127.0.0.1:" + identity.getAddress().getPort(),
                "service-secret", Duration.ofSeconds(2));
    }

    private static ReactiveResilience4JCircuitBreakerFactory breakers() {
        ReactiveResilience4JCircuitBreakerFactory factory = new ReactiveResilience4JCircuitBreakerFactory(
                CircuitBreakerRegistry.ofDefaults(), TimeLimiterRegistry.ofDefaults(), null,
                new Resilience4JConfigurationProperties());
        new UnavailableService().circuitBreakers(Duration.ofSeconds(5)).customize(factory);
        return factory;
    }

    @AfterEach
    void stopIdentity() {
        identity.stop(0);
    }

    private MockServerWebExchange run(MockServerHttpRequest.BaseBuilder<?> request) {
        MockServerWebExchange exchange = MockServerWebExchange.from(request);
        filter.filter(exchange, chain).block(Duration.ofSeconds(5));
        exchange.getResponse().setComplete().block(Duration.ofSeconds(5));  // as the proxied route would
        return exchange;
    }

    @Test
    void anAcceptedTokenGoesOnWithARequestIdAndWithoutACallerSuppliedInternalToken() {
        MockServerWebExchange exchange = run(MockServerHttpRequest.get("/api/documents")
                .header("Authorization", "Bearer good")
                .header("X-Internal-Token", "guessed"));

        assertNotNull(forwarded.get());
        assertNull(forwarded.get().getRequest().getHeaders().getFirst("X-Internal-Token"));
        String requestId = forwarded.get().getRequest().getHeaders().getFirst("X-Request-Id");
        assertNotNull(requestId);
        assertEquals(requestId, exchange.getResponse().getHeaders().getFirst("X-Request-Id"));
        assertEquals("/api/documents", checkedPath.get());
        assertEquals("service-secret", internalToken.get());
    }

    @Test
    void identityRefusalsReachTheCallerAsTheyAre() {
        answerStatus = 403;
        answerBody = "{\"status\":403,\"code\":\"PASSWORD_CHANGE_REQUIRED\"}";

        MockServerWebExchange exchange = run(MockServerHttpRequest.get("/api/documents")
                .header("Authorization", "Bearer pending"));

        assertNull(forwarded.get());
        assertEquals(HttpStatus.FORBIDDEN, exchange.getResponse().getStatusCode());
        assertTrue(exchange.getResponse().getBodyAsString().block().contains("PASSWORD_CHANGE_REQUIRED"));
    }

    @Test
    void whenIdentityIsDownTheRequestIsRefusedNotLetThrough() {
        identity.stop(0);

        MockServerWebExchange exchange = run(MockServerHttpRequest.get("/api/documents")
                .header("Authorization", "Bearer any"));

        assertNull(forwarded.get());
        assertEquals(HttpStatus.SERVICE_UNAVAILABLE, exchange.getResponse().getStatusCode());
    }

    @Test
    void theNotificationSocketIsCheckedByItsQueryToken() {
        answerStatus = 401;
        run(MockServerHttpRequest.get("/ws/notifications?token=old"));

        assertNull(forwarded.get());
        assertEquals("/ws/notifications", checkedPath.get());
    }

    @Test
    void signInAndRequestsWithoutATokenAreNotChecked() {
        answerStatus = 401;
        run(MockServerHttpRequest.post("/api/auth/login").header("Authorization", "Bearer stale"));
        assertNotNull(forwarded.getAndSet(null));
        run(MockServerHttpRequest.get("/api/documents"));
        assertNotNull(forwarded.get());
        assertNull(checkedPath.get());
    }
}
