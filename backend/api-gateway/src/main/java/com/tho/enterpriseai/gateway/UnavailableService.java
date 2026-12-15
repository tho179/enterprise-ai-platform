package com.tho.enterpriseai.gateway;

import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.github.resilience4j.timelimiter.TimeLimiterConfig;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.circuitbreaker.resilience4j.ReactiveResilience4JCircuitBreakerFactory;
import org.springframework.cloud.circuitbreaker.resilience4j.Resilience4JConfigBuilder;
import org.springframework.cloud.client.circuitbreaker.Customizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.web.reactive.function.server.RequestPredicates;
import org.springframework.web.reactive.function.server.RouterFunction;
import org.springframework.web.reactive.function.server.RouterFunctions;
import org.springframework.web.reactive.function.server.ServerResponse;

import java.time.Duration;
import java.util.Map;

/**
 * What happens when a service behind the gateway is down (ADR 0019). Each route
 * has a circuit breaker: once half of its last calls (at least five) could not
 * connect or timed out, the route answers 503 at once for 10 seconds, then lets
 * two trial requests through. The other routes are not affected. An error status
 * is the service's own answer: it is passed on and does not count.
 */
@Configuration
public class UnavailableService {

    static final String FALLBACK_PATH = "/unavailable";

    @Bean
    public Customizer<ReactiveResilience4JCircuitBreakerFactory> circuitBreakers(
            @Value("${spring.cloud.gateway.server.webflux.httpclient.response-timeout}") Duration responseTimeout
    ) {
        CircuitBreakerConfig breaker = CircuitBreakerConfig.custom()
                .slidingWindowSize(10)
                .minimumNumberOfCalls(5)
                .failureRateThreshold(50)
                .waitDurationInOpenState(Duration.ofSeconds(10))
                .permittedNumberOfCallsInHalfOpenState(2)
                .build();
        // The proxy's own timeout decides; the breaker's default of one second would cut answers short.
        TimeLimiterConfig time = TimeLimiterConfig.custom().timeoutDuration(responseTimeout.plusSeconds(10)).build();
        return factory -> factory.configureDefault(id -> new Resilience4JConfigBuilder(id)
                .circuitBreakerConfig(breaker).timeLimiterConfig(time).build());
    }

    /** Where the breakers forward a request they could not deliver. */
    @Bean
    public RouterFunction<ServerResponse> unavailable() {
        return RouterFunctions.route(RequestPredicates.path(FALLBACK_PATH), request ->
                ServerResponse.status(HttpStatus.SERVICE_UNAVAILABLE)
                        .contentType(MediaType.APPLICATION_JSON)
                        .bodyValue(Map.of("status", 503,
                                "message", "Chức năng này tạm thời không phản hồi, vui lòng thử lại sau ít phút.")));
    }
}
