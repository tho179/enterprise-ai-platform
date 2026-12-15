package com.tho.enterpriseai.feed;

import com.tho.enterpriseai.holiday.PublicHoliday;
import com.tho.enterpriseai.leave.LeaveRequestEntity;
import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.ticket.TicketEntity;
import org.springframework.stereotype.Component;

/**
 * Tells work-service what it needs to add up working time: public holidays,
 * approved days off and the tickets the IT staff handle (ADR 0018). Called
 * inside the transaction that makes the change (EventPublisher).
 */
@Component
public class WorkFeed {

    private final EventPublisher events;

    public WorkFeed(EventPublisher events) {
        this.events = events;
    }

    public void holidayChanged(PublicHoliday holiday, boolean active) {
        events.publish(Events.HOLIDAY_CHANGED, new Events.HolidayChanged(holiday.getDay(), holiday.getName(), active));
    }

    public void leaveChanged(LeaveRequestEntity leave) {
        events.publish(Events.LEAVE_CHANGED, toEvent(leave));
    }

    /** A ticket nobody has taken yet is nobody's work. */
    public void ticketChanged(TicketEntity ticket) {
        if (ticket.getAssignee() != null) {
            events.publish(Events.TICKET_CHANGED, toEvent(ticket));
        }
    }

    static Events.LeaveChanged toEvent(LeaveRequestEntity leave) {
        return new Events.LeaveChanged(leave.getId(), leave.getUser().getId(), leave.getStartDate(), leave.getEndDate(),
                LeaveRequestEntity.APPROVED.equals(leave.getStatus()));
    }

    static Events.TicketChanged toEvent(TicketEntity ticket) {
        return new Events.TicketChanged(ticket.getId(), ticket.getTicketCode(), ticket.getTitle(), ticket.getPriority(),
                ticket.getStatus(), ticket.getAssignee().getId(), ticket.getCreatedAt(), ticket.getAssignedAt(),
                ticket.getResolvedAt(), ticket.getReopenCount());
    }
}
