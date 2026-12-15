package com.tho.enterpriseai.messaging;

import io.micrometer.tracing.Tracer;
import io.micrometer.tracing.propagation.Propagator;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;

/**
 * The W3C {@code traceparent} of the request being handled. It is stored with the
 * event, because the event leaves later, from the relay's own thread.
 */
@Component
public class TraceHeader {

    static final String NAME = "traceparent";

    private final ObjectProvider<Tracer> tracer;
    private final ObjectProvider<Propagator> propagator;

    public TraceHeader(ObjectProvider<Tracer> tracer, ObjectProvider<Propagator> propagator) {
        this.tracer = tracer;
        this.propagator = propagator;
    }

    /** Null outside a traced request. */
    String current() {
        Tracer current = tracer.getIfAvailable();
        Propagator writer = propagator.getIfAvailable();
        if (current == null || writer == null || current.currentSpan() == null) {
            return null;
        }
        Map<String, String> headers = new HashMap<>();
        writer.inject(current.currentSpan().context(), headers, Map::put);
        return headers.get(NAME);
    }
}
