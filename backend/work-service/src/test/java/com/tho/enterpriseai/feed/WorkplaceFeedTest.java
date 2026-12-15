package com.tho.enterpriseai.feed;

import com.tho.enterpriseai.config.ServiceClients;
import com.tho.enterpriseai.messaging.EventEnvelope;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import com.tho.enterpriseai.messaging.ProcessedEventRepository;
import io.micrometer.observation.ObservationRegistry;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

/** Each event leaves the copy as workplace-service now has it. */
class WorkplaceFeedTest {

    private final ObjectMapper json = JsonMapper.builder().build();
    private final PublicHolidayRepository holidays = mock(PublicHolidayRepository.class);
    private final ApprovedLeaveRepository leaves = mock(ApprovedLeaveRepository.class);
    private final HandledTicketRepository tickets = mock(HandledTicketRepository.class);
    private final TransactionTemplate transaction = mock(TransactionTemplate.class);
    // Port 9 is the discard port: nothing answers.
    private final WorkplaceFeed feed = new WorkplaceFeed(holidays, leaves, tickets,
            new InboxGuard(mock(ProcessedEventRepository.class), json, Clock.systemUTC()), transaction,
            Clock.systemUTC(), new ServiceClients(ObservationRegistry.NOOP, "t"), "http://127.0.0.1:9");

    private Message message(String type, Object payload) {
        EventEnvelope envelope = new EventEnvelope(UUID.randomUUID(), type, "workplace-service", Instant.now(),
                null, json.valueToTree(payload));
        return new Message(json.writeValueAsString(envelope).getBytes(StandardCharsets.UTF_8), new MessageProperties());
    }

    @Test
    void approvedLeaveIsKeptAndCancelledLeaveRemoved() {
        UUID id = UUID.randomUUID();
        LocalDate day = LocalDate.parse("2026-12-14");
        feed.onChange(message(Events.LEAVE_CHANGED, new Events.LeaveChanged(id, UUID.randomUUID(), day, day, true)));
        ArgumentCaptor<ApprovedLeave> saved = ArgumentCaptor.forClass(ApprovedLeave.class);
        verify(leaves).save(saved.capture());
        assertEquals(day, saved.getValue().getStartDate());

        feed.onChange(message(Events.LEAVE_CHANGED, new Events.LeaveChanged(id, UUID.randomUUID(), day, day, false)));
        verify(leaves).deleteById(id);
        feed.onChange(message(Events.HOLIDAY_CHANGED, new Events.HolidayChanged(day, "Lễ", false)));
        verify(holidays).deleteById(day);
    }

    @Test
    void aTicketIsStoredWithWhoHandlesIt() {
        UUID assignee = UUID.randomUUID();
        LocalDateTime now = LocalDateTime.parse("2026-12-11T09:00:00");
        feed.onChange(message(Events.TICKET_CHANGED, new Events.TicketChanged(UUID.randomUUID(), "IT-2026-0001", "VPN",
                "HIGH", "RESOLVED", assignee, now, now, now.plusHours(1), 1)));
        ArgumentCaptor<HandledTicket> saved = ArgumentCaptor.forClass(HandledTicket.class);
        verify(tickets).save(saved.capture());
        assertEquals(assignee, saved.getValue().getAssigneeId());
        assertEquals(1, saved.getValue().getReopenCount());
    }

    @Test
    void whenWorkplaceIsUnreachableAtStartupTheCopiesStay() {
        feed.loadAll();
        verifyNoInteractions(transaction);
    }
}
