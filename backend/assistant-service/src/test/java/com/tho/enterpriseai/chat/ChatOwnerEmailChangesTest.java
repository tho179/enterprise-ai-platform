package com.tho.enterpriseai.chat;

import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

class ChatOwnerEmailChangesTest {

    @Test
    void conversationsFollowTheNewEmail() {
        ChatSessionRepository sessions = mock(ChatSessionRepository.class);
        ChatOwnerEmailChanges consumer = new ChatOwnerEmailChanges(sessions, mock(InboxGuard.class));

        consumer.apply(new Events.UserEmailChanged(UUID.randomUUID(), "duchl224@congty.com", "duchl224@congty.vn"));

        verify(sessions).moveToEmail("duchl224@congty.com", "duchl224@congty.vn");
    }
}
