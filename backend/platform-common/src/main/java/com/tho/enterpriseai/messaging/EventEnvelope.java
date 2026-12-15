package com.tho.enterpriseai.messaging;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

import java.time.Instant;
import java.util.UUID;

/**
 * What travels on the wire: a unique id (consumers drop repeats by it), the type
 * (also the routing key), when and where it happened, the trace of the request
 * that caused it (null when there is none), and the payload.
 */
public record EventEnvelope(UUID id, String type, String source, Instant occurredAt, String traceParent,
                            JsonNode payload) {

    public <T> T payloadAs(ObjectMapper json, Class<T> type) {
        return json.treeToValue(payload, type);
    }
}
