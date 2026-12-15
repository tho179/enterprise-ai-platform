package com.tho.enterpriseai.feed;

import com.tho.enterpriseai.holiday.PublicHolidayRepository;
import com.tho.enterpriseai.leave.LeaveRequestEntity;
import com.tho.enterpriseai.leave.LeaveRequestRepository;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.ticket.TicketRepository;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;

/**
 * The state behind the WorkFeed events, read by work-service when it starts: it
 * fills an empty database and makes up for events it missed. Only services reach
 * {@code /internal/**} (InternalTokenFilter).
 */
@RestController
@RequestMapping("/internal/work-feed")
@Transactional(readOnly = true)
public class WorkFeedController {

    private final PublicHolidayRepository holidays;
    private final LeaveRequestRepository leaves;
    private final TicketRepository tickets;

    public WorkFeedController(PublicHolidayRepository holidays, LeaveRequestRepository leaves, TicketRepository tickets) {
        this.holidays = holidays;
        this.leaves = leaves;
        this.tickets = tickets;
    }

    @GetMapping("/holidays")
    public List<Events.HolidayChanged> holidays() {
        return holidays.findAll().stream()
                .map(holiday -> new Events.HolidayChanged(holiday.getDay(), holiday.getName(), true)).toList();
    }

    /** Approved leave that ends on this day or later. */
    @GetMapping("/leaves")
    public List<Events.LeaveChanged> leaves(@RequestParam LocalDate since) {
        return leaves.findByStatusAndEndDateGreaterThanEqual(LeaveRequestEntity.APPROVED, since).stream()
                .map(WorkFeed::toEvent).toList();
    }

    /** Tickets someone took that were sent on this day or later, or are not resolved yet. */
    @GetMapping("/tickets")
    public List<Events.TicketChanged> tickets(@RequestParam LocalDate since) {
        return tickets.takenSince(since.atStartOfDay()).stream().map(WorkFeed::toEvent).toList();
    }
}
