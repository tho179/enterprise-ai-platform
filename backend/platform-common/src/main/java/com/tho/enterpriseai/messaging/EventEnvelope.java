package com.tho.enterpriseai.messaging;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

import java.time.Instant;
import java.util.UUID;

/**
 * What travels on the wire: a unique id (consumers drop repeats by it), the type
 * (also the routing key), when and where it happened, and the payload.
 */
public record EventEnvelope(UUID id, String type, String source, Instant occurredAt, JsonNode payload) {

    public <T> T payloadAs(ObjectMapper json, Class<T> type) {
        return json.treeToValue(payload, type);
    }
}
