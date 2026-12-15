package com.tho.enterpriseai.notification;

import com.tho.enterpriseai.messaging.EventEnvelope;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import com.tho.enterpriseai.messaging.ProcessedEventRepository;
import org.junit.jupiter.api.Test;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageProperties;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** document-service asks for reviewers to be told; a repeated delivery tells nobody twice. */
class NotificationRequestsTest {

    private final ObjectMapper json = JsonMapper.builder().build();
    private final NotificationService notifications = mock(NotificationService.class);
    private final ProcessedEventRepository processed = mock(ProcessedEventRepository.class);
    private final NotificationRequests requests =
            new NotificationRequests(notifications, new InboxGuard(processed, json, Clock.systemUTC()));

    private Message message(UUID eventId, Events.NotificationRequested request) {
        EventEnvelope envelope = new EventEnvelope(eventId, Events.NOTIFICATION_REQUESTED, "document-service",
                Instant.now(), null, json.valueToTree(request));
        return new Message(json.writeValueAsString(envelope).getBytes(StandardCharsets.UTF_8), new MessageProperties());
    }

    @Test
    void everyListedRoleIsToldOnce() {
        UUID eventId = UUID.randomUUID();
        Message message = message(eventId, new Events.NotificationRequested(
                null, List.of("ADMIN", "MANAGER"), "Tài liệu chờ duyệt", "\"Nội quy\" chờ duyệt", "/documents/1"));
        when(processed.existsById(eventId)).thenReturn(false, true);

        requests.onNotificationRequested(message);
        requests.onNotificationRequested(message);  // RabbitMQ delivered it again

        verify(notifications, times(1)).notifyRole(eq("ADMIN"), eq(null), anyString(), anyString(), eq("/documents/1"));
        verify(notifications, times(1)).notifyRole(eq("MANAGER"), eq(null), anyString(), anyString(), eq("/documents/1"));
        verify(notifications, never()).notifyUser(any(), anyString(), anyString(), anyString());
    }

    @Test
    void onePersonCanBeToldDirectly() {
        UUID userId = UUID.randomUUID();
        requests.onNotificationRequested(message(UUID.randomUUID(),
                new Events.NotificationRequested(userId, null, "t", "b", "/x")));

        verify(notifications).notifyUser(userId, "t", "b", "/x");
    }
}
