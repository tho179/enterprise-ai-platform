package com.tho.enterpriseai.ai;

import com.tho.enterpriseai.messaging.EventEnvelope;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import com.tho.enterpriseai.messaging.MessagingConfig;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.context.annotation.Bean;
import org.springframework.stereotype.Component;

/**
 * document-service changed what the AI stores hold, so a cached answer may cite a
 * passage that is gone or miss a new one: drop them all (ADR 0007). Repeats are
 * harmless, so this consumer needs no inbox.
 */
@Component
public class AnswerCacheInvalidation {

    static final String QUEUE = "assistant.answer-cache";
    private static final Logger logger = LoggerFactory.getLogger(AnswerCacheInvalidation.class);

    private final AiAnswerCache answerCache;
    private final InboxGuard inbox;

    public AnswerCacheInvalidation(AiAnswerCache answerCache, InboxGuard inbox) {
        this.answerCache = answerCache;
        this.inbox = inbox;
    }

    @Bean
    public Declarables answerCacheQueue() {
        return MessagingConfig.consumerQueue(QUEUE, Events.DOCUMENT_INDEX_CHANGED);
    }

    @RabbitListener(queues = QUEUE)
    public void onIndexChanged(Message message) {
        EventEnvelope envelope = inbox.read(message);
        Events.DocumentIndexChanged change = inbox.payload(envelope, Events.DocumentIndexChanged.class);
        answerCache.invalidateAll();
        logger.info("Answer cache cleared: document {} {}", change.documentId(), change.reason());
    }
}
