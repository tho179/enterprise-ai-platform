package com.tho.enterpriseai.messaging;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import tools.jackson.databind.ObjectMapper;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.util.UUID;

/**
 * Records an event in the outbox. Called inside the transaction that makes the
 * change (when there is one), so both commit or neither does; OutboxRelay sends it.
 */
@Component
public class EventPublisher {

    private final OutboxRepository outbox;
    private final ObjectMapper json;
    private final Clock clock;
    private final TraceHeader trace;
    private final String source;

    public EventPublisher(
            OutboxRepository outbox,
            ObjectMapper json,
            Clock clock,
            TraceHeader trace,
            @Value("${spring.application.name}") String source
    ) {
        this.outbox = outbox;
        this.json = json;
        this.clock = clock;
        this.trace = trace;
        this.source = source;
    }

    public UUID publish(String type, Object payload) {
        UUID id = UUID.randomUUID();
        EventEnvelope envelope = new EventEnvelope(id, type, source, Instant.now(clock), trace.current(),
                json.valueToTree(payload));
        outbox.save(OutboxEvent.builder()
                .id(id)
                .eventType(type)
                .envelope(json.writeValueAsString(envelope))
                .createdAt(LocalDateTime.now(clock))
                .attempts(0)
                .build());
        return id;
    }
}
