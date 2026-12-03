package com.tho.enterpriseai.chat;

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
 * Conversations are kept by the owner's e-mail (the claim in the token). When an
 * administrator changes that e-mail, they move with it, so the person keeps their
 * history. ai_audit_logs keep the address used at the time on purpose.
 */
@Component
public class ChatOwnerEmailChanges {

    static final String QUEUE = "assistant.user-email";
    private static final Logger logger = LoggerFactory.getLogger(ChatOwnerEmailChanges.class);

    private final ChatSessionRepository sessions;
    private final InboxGuard inbox;

    ChatOwnerEmailChanges(ChatSessionRepository sessions, InboxGuard inbox) {
        this.sessions = sessions;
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
        int moved = sessions.moveToEmail(change.oldEmail(), change.newEmail());
        logger.info("{} conversation(s) of user {} moved to the new e-mail", moved, change.userId());
    }
}
