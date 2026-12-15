package com.tho.enterpriseai.feed;

import com.tho.enterpriseai.leave.LeaveRequestEntity;
import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.ticket.TicketEntity;
import com.tho.enterpriseai.user.User;
import org.junit.jupiter.api.Test;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

/** What work-service is told: days off while approved, and tickets once someone works on them. */
class WorkFeedTest {

    private final EventPublisher events = mock(EventPublisher.class);
    private final WorkFeed feed = new WorkFeed(events);
    private final User person = User.builder().id(UUID.randomUUID()).fullName("Long").role("IT_SUPPORT").build();

    @Test
    void aCancelledLeaveIsNoLongerApprovedAndItsReasonIsNotSent() {
        LocalDate day = LocalDate.parse("2026-12-14");
        LeaveRequestEntity leave = LeaveRequestEntity.builder().id(UUID.randomUUID()).user(person)
                .startDate(day).endDate(day).reason("khám bệnh").status(LeaveRequestEntity.CANCELLED).build();
        feed.leaveChanged(leave);
        verify(events).publish(Events.LEAVE_CHANGED,
                new Events.LeaveChanged(leave.getId(), person.getId(), day, day, false));
    }

    @Test
    void aTicketNobodyTookIsNotSentAndATakenOneCarriesItsReopenCount() {
        LocalDateTime now = LocalDateTime.parse("2026-12-11T09:00:00");
        TicketEntity ticket = TicketEntity.builder().id(UUID.randomUUID()).ticketCode("IT-2026-0001").title("VPN")
                .description("máy của tôi").priority("HIGH").status("OPEN").createdAt(now).reopenCount(2).build();
        feed.ticketChanged(ticket);
        verify(events, never()).publish(any(), any());

        ticket.setAssignee(person);
        feed.ticketChanged(ticket);
        verify(events).publish(eq(Events.TICKET_CHANGED), eq(new Events.TicketChanged(ticket.getId(), "IT-2026-0001", "VPN",
                "HIGH", "OPEN", person.getId(), now, null, null, 2)));
    }
}
