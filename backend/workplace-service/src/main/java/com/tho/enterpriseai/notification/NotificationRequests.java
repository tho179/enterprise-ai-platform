package com.tho.enterpriseai.notification;

import com.tho.enterpriseai.messaging.EventEnvelope;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import com.tho.enterpriseai.messaging.MessagingConfig;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.context.annotation.Bean;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/**
 * Notifications asked for by other services, e.g. document-service when a version
 * waits for review. The inbox drops a repeated event, so nobody is told twice.
 */
@Component
public class NotificationRequests {

    static final String QUEUE = "workplace.notifications";

    private final NotificationService notifications;
    private final InboxGuard inbox;

    public NotificationRequests(NotificationService notifications, InboxGuard inbox) {
        this.notifications = notifications;
        this.inbox = inbox;
    }

    @Bean
    public Declarables notificationRequestQueue() {
        return MessagingConfig.consumerQueue(QUEUE, Events.NOTIFICATION_REQUESTED);
    }

    @RabbitListener(queues = QUEUE)
    @Transactional
    public void onNotificationRequested(Message message) {
        EventEnvelope envelope = inbox.read(message);
        if (!inbox.firstDelivery(envelope)) {
            return;
        }
        Events.NotificationRequested request = inbox.payload(envelope, Events.NotificationRequested.class);
        if (request.userId() != null) {
            notifications.notifyUser(request.userId(), request.title(), request.body(), request.href());
        }
        if (request.roles() != null) {
            for (String role : request.roles()) {
                notifications.notifyRole(role, null, request.title(), request.body(), request.href());
            }
        }
    }
}
