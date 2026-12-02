package com.tho.enterpriseai.messaging;

import org.springframework.amqp.core.Message;
import org.springframework.stereotype.Component;
import tools.jackson.databind.ObjectMapper;

import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.LocalDateTime;
import java.util.UUID;

/**
 * Reads an incoming event and drops repeats. Call {@link #firstDelivery} inside
 * the handler's transaction: the inbox row and the handler's changes commit
 * together, so an event is applied exactly once even though it may arrive twice.
 */
@Component
public class InboxGuard {

    private final ProcessedEventRepository processed;
    private final ObjectMapper json;
    private final Clock clock;

    public InboxGuard(ProcessedEventRepository processed, ObjectMapper json, Clock clock) {
        this.processed = processed;
        this.json = json;
        this.clock = clock;
    }

    public EventEnvelope read(Message message) {
        return json.readValue(new String(message.getBody(), StandardCharsets.UTF_8), EventEnvelope.class);
    }

    public <T> T payload(EventEnvelope envelope, Class<T> type) {
        return envelope.payloadAs(json, type);
    }

    /** True the first time this event id is seen, and records it. */
    public boolean firstDelivery(EventEnvelope envelope) {
        if (processed.existsById(envelope.id())) {
            return false;
        }
        processed.save(new ProcessedEvent(envelope.id(), envelope.type(), LocalDateTime.now(clock)));
        return true;
    }
}
