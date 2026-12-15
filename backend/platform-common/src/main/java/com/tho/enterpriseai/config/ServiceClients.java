package com.tho.enterpriseai.config;

import com.tho.enterpriseai.security.InternalTokenFilter;
import io.micrometer.observation.ObservationRegistry;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.time.Duration;

/**
 * Builds the HTTP clients the services call each other with: the shared internal
 * token, a timeout on every call, and the trace carried along (ADR 0019).
 */
@Component
public class ServiceClients {

    private final ObservationRegistry observations;
    private final String internalToken;

    public ServiceClients(ObservationRegistry observations, @Value("${app.internal-token:}") String internalToken) {
        this.observations = observations;
        this.internalToken = internalToken;
    }

    public RestClient to(String baseUrl, Duration connect, Duration read) {
        return builder(baseUrl, connect, read).build();
    }

    /** The same with a circuit breaker: for calls made while a person waits for the answer. */
    public RestClient guarded(String name, String baseUrl, Duration connect, Duration read) {
        return builder(baseUrl, connect, read).requestInterceptor(new CircuitBreakerInterceptor(name)).build();
    }

    private RestClient.Builder builder(String baseUrl, Duration connect, Duration read) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(connect);
        factory.setReadTimeout(read);
        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(factory)
                .observationRegistry(observations)
                .defaultHeader(InternalTokenFilter.HEADER, internalToken);
    }
}
