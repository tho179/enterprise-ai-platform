package com.tho.enterpriseai.config;

import io.micrometer.observation.ObservationPredicate;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.server.observation.ServerRequestObservationContext;

/** Tracing itself is set up by Spring Boot; this leaves the container health checks out of it. */
@Configuration
public class TracingConfig {

    @Bean
    public ObservationPredicate noHealthChecks() {
        return (name, context) -> !(context instanceof ServerRequestObservationContext request
                && request.getCarrier().getRequestURI().startsWith("/actuator"));
    }
}
