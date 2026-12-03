package com.tho.enterpriseai.document;

import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

class DocumentOwnerEmailChangesTest {

    @Test
    void anOwnerKeepsTheirDocumentsUnderTheNewEmail() {
        DocumentRepository documents = mock(DocumentRepository.class);
        DocumentOwnerEmailChanges consumer = new DocumentOwnerEmailChanges(documents, mock(InboxGuard.class));

        consumer.apply(new Events.UserEmailChanged(UUID.randomUUID(), "old.ql@congty.vn", "new.ql@congty.vn"));

        verify(documents).moveOwnerEmail("old.ql@congty.vn", "new.ql@congty.vn");
    }
}
