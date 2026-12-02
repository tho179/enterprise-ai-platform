package com.tho.enterpriseai.messaging;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.AmqpException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageBuilder;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.LocalDateTime;
import java.util.List;

/**
 * Sends outbox events to RabbitMQ in the order they were written, then marks
 * them sent. Delivery is at least once: a crash between sending and marking
 * sends the event again, which consumers drop by its id (InboxGuard).
 */
@Component
public class OutboxRelay {

    private static final Logger logger = LoggerFactory.getLogger(OutboxRelay.class);

    private final OutboxRepository outbox;
    private final RabbitTemplate rabbit;
    private final Clock clock;
    private boolean brokerDown;

    public OutboxRelay(OutboxRepository outbox, RabbitTemplate rabbit, Clock clock) {
        this.outbox = outbox;
        this.rabbit = rabbit;
        this.clock = clock;
    }

    @Scheduled(initialDelayString = "${app.outbox.relay-interval-ms:1000}",
            fixedDelayString = "${app.outbox.relay-interval-ms:1000}")
    public void relay() {
        List<OutboxEvent> pending = outbox.findTop100ByPublishedAtIsNullOrderByCreatedAtAsc();
        for (OutboxEvent event : pending) {
            try {
                rabbit.send(Events.EXCHANGE, event.getEventType(), toMessage(event));
            } catch (AmqpException unreachable) {
                event.setAttempts(event.getAttempts() + 1);
                outbox.save(event);
                if (!brokerDown) {
                    logger.warn("RabbitMQ unreachable; {} event(s) wait in the outbox: {}",
                            pending.size(), unreachable.getMessage());
                    brokerDown = true;
                }
                return;  // keep the order: try again from this event next round
            }
            event.setPublishedAt(LocalDateTime.now(clock));
            outbox.save(event);
        }
        if (brokerDown && !pending.isEmpty()) {
            logger.info("RabbitMQ reachable again; outbox drained");
        }
        brokerDown = false;
    }

    /** Keep a day of sent events for tracing. */
    @Scheduled(cron = "${app.outbox.cleanup-cron:0 15 * * * *}")
    public void cleanUp() {
        outbox.deletePublishedBefore(LocalDateTime.now(clock).minusDays(1));
    }

    private static Message toMessage(OutboxEvent event) {
        MessageProperties properties = new MessageProperties();
        properties.setMessageId(event.getId().toString());
        properties.setType(event.getEventType());
        properties.setContentType(MessageProperties.CONTENT_TYPE_JSON);
        properties.setContentEncoding(StandardCharsets.UTF_8.name());
        properties.setDeliveryMode(MessageDeliveryMode.PERSISTENT);
        return MessageBuilder.withBody(event.getEnvelope().getBytes(StandardCharsets.UTF_8))
                .andProperties(properties)
                .build();
    }
}
