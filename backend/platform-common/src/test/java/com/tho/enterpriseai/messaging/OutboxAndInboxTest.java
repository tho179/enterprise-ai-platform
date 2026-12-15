package com.tho.enterpriseai.messaging;

import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.amqp.AmqpConnectException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** An event goes into the outbox, out to RabbitMQ in order, and is read back once. */
class OutboxAndInboxTest {

    private final Clock clock = Clock.fixed(Instant.parse("2026-11-29T03:00:00Z"), ZoneId.of("Asia/Ho_Chi_Minh"));
    private final ObjectMapper json = JsonMapper.builder().build();
    private final OutboxRepository outbox = mock(OutboxRepository.class);
    private final ProcessedEventRepository processed = mock(ProcessedEventRepository.class);
    private final RabbitTemplate rabbit = mock(RabbitTemplate.class);

    private final TraceHeader trace = mock(TraceHeader.class);
    private final EventPublisher publisher = new EventPublisher(outbox, json, clock, trace, "document-service");
    private final OutboxRelay relay = new OutboxRelay(outbox, rabbit, json, clock);
    private final InboxGuard inbox = new InboxGuard(processed, json, clock);

    private OutboxEvent published(String type, Object payload) {
        publisher.publish(type, payload);
        ArgumentCaptor<OutboxEvent> saved = ArgumentCaptor.forClass(OutboxEvent.class);
        verify(outbox).save(saved.capture());
        return saved.getValue();
    }

    @Test
    void anEventIsWrittenToTheOutboxAndReadBackByAConsumer() {
        UUID documentId = UUID.randomUUID();
        OutboxEvent row = published(Events.DOCUMENT_INDEX_CHANGED, new Events.DocumentIndexChanged(documentId, "ingested"));

        assertEquals(Events.DOCUMENT_INDEX_CHANGED, row.getEventType());
        assertNull(row.getPublishedAt());

        Message message = new Message(row.getEnvelope().getBytes(StandardCharsets.UTF_8), new MessageProperties());
        EventEnvelope envelope = inbox.read(message);
        assertEquals(row.getId(), envelope.id());
        assertEquals("document-service", envelope.source());
        Events.DocumentIndexChanged change = inbox.payload(envelope, Events.DocumentIndexChanged.class);
        assertEquals(documentId, change.documentId());
        assertEquals("ingested", change.reason());
    }

    @Test
    void theRelaySendsWithTheEventIdAndMarksItSent() {
        OutboxEvent row = published(Events.NOTIFICATION_REQUESTED,
                new Events.NotificationRequested(null, List.of("ADMIN"), "t", "b", "/x"));
        when(outbox.findTop100ByPublishedAtIsNullOrderByCreatedAtAsc()).thenReturn(List.of(row));

        relay.relay();

        ArgumentCaptor<Message> sent = ArgumentCaptor.forClass(Message.class);
        verify(rabbit).send(eq(Events.EXCHANGE), eq(Events.NOTIFICATION_REQUESTED), sent.capture());
        assertEquals(row.getId().toString(), sent.getValue().getMessageProperties().getMessageId());
        assertNotNull(row.getPublishedAt());
    }

    @Test
    void theTraceOfTheRequestTravelsWithTheEvent() {
        String header = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01";
        when(trace.current()).thenReturn(header);
        OutboxEvent row = published("a", "p");
        when(outbox.findTop100ByPublishedAtIsNullOrderByCreatedAtAsc()).thenReturn(List.of(row));

        relay.relay();

        ArgumentCaptor<Message> sent = ArgumentCaptor.forClass(Message.class);
        verify(rabbit).send(eq(Events.EXCHANGE), eq("a"), sent.capture());
        assertEquals(header, sent.getValue().getMessageProperties().getHeader("traceparent"));
    }

    @Test
    void whileTheBrokerIsDownEventsStayInTheOutboxInOrder() {
        OutboxEvent first = OutboxEvent.builder().id(UUID.randomUUID()).eventType("a").envelope("{}").build();
        OutboxEvent second = OutboxEvent.builder().id(UUID.randomUUID()).eventType("b").envelope("{}").build();
        when(outbox.findTop100ByPublishedAtIsNullOrderByCreatedAtAsc()).thenReturn(List.of(first, second));
        doThrow(new AmqpConnectException(new java.net.ConnectException("refused")))
                .when(rabbit).send(eq(Events.EXCHANGE), eq("a"), any(Message.class));

        relay.relay();

        assertNull(first.getPublishedAt());
        assertEquals(1, first.getAttempts());
        verify(rabbit, never()).send(eq(Events.EXCHANGE), eq("b"), any(Message.class));
    }

    @Test
    void theInboxLetsAnEventThroughOnlyOnce() {
        EventEnvelope envelope = new EventEnvelope(UUID.randomUUID(), "x", "s", Instant.now(), null, json.valueToTree("p"));
        when(processed.existsById(envelope.id())).thenReturn(false, true);

        assertTrue(inbox.firstDelivery(envelope));
        assertFalse(inbox.firstDelivery(envelope));
        verify(processed).save(any(ProcessedEvent.class));
    }
}
