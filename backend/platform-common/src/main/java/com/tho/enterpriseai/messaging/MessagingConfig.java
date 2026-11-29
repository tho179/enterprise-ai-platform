package com.tho.enterpriseai.messaging;

import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Declarable;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.QueueBuilder;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.ArrayList;
import java.util.List;

/** The shared exchanges; every service declares them (declaring is idempotent). */
@Configuration
public class MessagingConfig {

    @Bean
    public TopicExchange eventsExchange() {
        return new TopicExchange(Events.EXCHANGE, true, false);
    }

    @Bean
    public DirectExchange deadLetterExchange() {
        return new DirectExchange(Events.DEAD_LETTER_EXCHANGE, true, false);
    }

    /**
     * A consumer's durable queue bound to the given event types, with its dead-letter
     * queue {@code <queue>.dlq}: a message the consumer still fails after its retries
     * is parked there for a person to look at, instead of being redelivered forever.
     */
    public static Declarables consumerQueue(String queue, String... eventTypes) {
        Queue main = QueueBuilder.durable(queue)
                .deadLetterExchange(Events.DEAD_LETTER_EXCHANGE)
                .deadLetterRoutingKey(queue)
                .build();
        Queue dead = QueueBuilder.durable(queue + ".dlq").build();
        List<Declarable> declarables = new ArrayList<>(List.of(main, dead,
                new Binding(dead.getName(), Binding.DestinationType.QUEUE, Events.DEAD_LETTER_EXCHANGE, queue, null)));
        TopicExchange events = new TopicExchange(Events.EXCHANGE, true, false);
        for (String type : eventTypes) {
            declarables.add(BindingBuilder.bind(main).to(events).with(type));
        }
        return new Declarables(declarables);
    }
}
