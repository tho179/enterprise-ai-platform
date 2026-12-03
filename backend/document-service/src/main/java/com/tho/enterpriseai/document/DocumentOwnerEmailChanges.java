package com.tho.enterpriseai.document;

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
import org.springframework.transaction.annotation.Transactional;

/**
 * A document's owner is kept by e-mail (it decides who may add versions,
 * DocumentService.requireMayAddVersion). When an administrator changes that e-mail,
 * the owner keeps their documents.
 */
@Component
public class DocumentOwnerEmailChanges {

    static final String QUEUE = "document.user-email";
    private static final Logger logger = LoggerFactory.getLogger(DocumentOwnerEmailChanges.class);

    private final DocumentRepository documents;
    private final InboxGuard inbox;

    public DocumentOwnerEmailChanges(DocumentRepository documents, InboxGuard inbox) {
        this.documents = documents;
        this.inbox = inbox;
    }

    @Bean
    public Declarables userEmailQueue() {
        return MessagingConfig.consumerQueue(QUEUE, Events.USER_EMAIL_CHANGED);
    }

    @RabbitListener(queues = QUEUE)
    @Transactional
    public void onEmailChanged(Message message) {
        EventEnvelope envelope = inbox.read(message);
        if (!inbox.firstDelivery(envelope)) {
            return;
        }
        apply(inbox.payload(envelope, Events.UserEmailChanged.class));
    }

    void apply(Events.UserEmailChanged change) {
        int moved = documents.moveOwnerEmail(change.oldEmail(), change.newEmail());
        logger.info("{} document(s) of user {} moved to the new owner e-mail", moved, change.userId());
    }
}
