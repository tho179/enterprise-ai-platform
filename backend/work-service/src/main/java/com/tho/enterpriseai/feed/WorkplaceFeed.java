package com.tho.enterpriseai.feed;

import com.tho.enterpriseai.config.ServiceClients;
import com.tho.enterpriseai.messaging.EventEnvelope;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import com.tho.enterpriseai.messaging.MessagingConfig;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Declarables;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.annotation.Bean;
import org.springframework.context.event.EventListener;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.time.Clock;
import java.time.Duration;
import java.time.LocalDate;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Keeps the copies of workplace-service's holidays, approved leave and handled
 * tickets: each event brings the full state of one of them, and at startup the
 * last year is read again, so nothing that happened meanwhile is missed.
 * Applying an event twice changes nothing.
 */
@Component
public class WorkplaceFeed {

    static final String QUEUE = "work.workplace-feed";
    /** More than a year, so a yearly evaluation finds its whole period after a fresh start. */
    private static final int DAYS_BACK = 400;
    private static final Logger logger = LoggerFactory.getLogger(WorkplaceFeed.class);

    private final PublicHolidayRepository holidays;
    private final ApprovedLeaveRepository leaves;
    private final HandledTicketRepository tickets;
    private final InboxGuard inbox;
    private final TransactionTemplate transaction;
    private final Clock clock;
    private final RestClient workplace;

    public WorkplaceFeed(
            PublicHolidayRepository holidays,
            ApprovedLeaveRepository leaves,
            HandledTicketRepository tickets,
            InboxGuard inbox,
            TransactionTemplate transaction,
            Clock clock,
            ServiceClients clients,
            @Value("${app.workplace-service-url:http://127.0.0.1:8084}") String workplaceUrl
    ) {
        this.holidays = holidays;
        this.leaves = leaves;
        this.tickets = tickets;
        this.inbox = inbox;
        this.transaction = transaction;
        this.clock = clock;
        this.workplace = clients.to(workplaceUrl + "/internal/work-feed", Duration.ofSeconds(3), Duration.ofSeconds(30));
    }

    @Bean
    public Declarables workplaceFeedQueue() {
        return MessagingConfig.consumerQueue(QUEUE, Events.HOLIDAY_CHANGED, Events.LEAVE_CHANGED, Events.TICKET_CHANGED);
    }

    @RabbitListener(queues = QUEUE)
    @Transactional
    public void onChange(Message message) {
        EventEnvelope envelope = inbox.read(message);
        switch (envelope.type()) {
            case Events.HOLIDAY_CHANGED -> apply(inbox.payload(envelope, Events.HolidayChanged.class));
            case Events.LEAVE_CHANGED -> apply(inbox.payload(envelope, Events.LeaveChanged.class));
            case Events.TICKET_CHANGED -> tickets.save(copy(inbox.payload(envelope, Events.TicketChanged.class)));
            default -> logger.warn("Unexpected event {} on {}", envelope.type(), QUEUE);
        }
    }

    private void apply(Events.HolidayChanged holiday) {
        if (holiday.active()) {
            holidays.save(new PublicHoliday(holiday.day(), holiday.name()));
        } else {
            holidays.deleteById(holiday.day());
        }
    }

    private void apply(Events.LeaveChanged leave) {
        if (leave.approved()) {
            leaves.save(copy(leave));
        } else {
            leaves.deleteById(leave.leaveId());
        }
    }

    @EventListener(ApplicationReadyEvent.class)
    public void loadAll() {
        LocalDate since = LocalDate.now(clock).minusDays(DAYS_BACK);
        try {
            List<Events.HolidayChanged> days = read("/holidays", since, new ParameterizedTypeReference<>() {
            });
            List<Events.LeaveChanged> away = read("/leaves", since, new ParameterizedTypeReference<>() {
            });
            List<Events.TicketChanged> handled = read("/tickets", since, new ParameterizedTypeReference<>() {
            });
            transaction.executeWithoutResult(status -> {
                holidays.deleteAllInBatch();
                holidays.saveAll(days.stream().map(day -> new PublicHoliday(day.day(), day.name())).toList());
                Set<UUID> approved = away.stream().map(Events.LeaveChanged::leaveId).collect(Collectors.toSet());
                leaves.deleteAll(leaves.findByEndDateGreaterThanEqual(since).stream()
                        .filter(leave -> !approved.contains(leave.getId())).toList());
                leaves.saveAll(away.stream().map(WorkplaceFeed::copy).toList());
                tickets.saveAll(handled.stream().map(WorkplaceFeed::copy).toList());
            });
            logger.info("Loaded from workplace-service: {} holiday(s), {} approved leave(s), {} ticket(s)",
                    days.size(), away.size(), handled.size());
        } catch (RestClientException unreachable) {
            // Events still arrive; the next start reads everything again.
            logger.warn("workplace-service unreachable at startup, its data not reloaded: {}", unreachable.getMessage());
        }
    }

    private <T> List<T> read(String path, LocalDate since, ParameterizedTypeReference<List<T>> type) {
        List<T> rows = workplace.get().uri(builder -> builder.path(path).queryParam("since", since).build())
                .retrieve().body(type);
        return rows == null ? List.of() : rows;
    }

    private static ApprovedLeave copy(Events.LeaveChanged leave) {
        return new ApprovedLeave(leave.leaveId(), leave.userId(), leave.startDate(), leave.endDate());
    }

    private static HandledTicket copy(Events.TicketChanged ticket) {
        return new HandledTicket(ticket.ticketId(), ticket.ticketCode(), ticket.title(), ticket.priority(),
                ticket.status(), ticket.assigneeId(), ticket.createdAt(), ticket.assignedAt(), ticket.resolvedAt(),
                ticket.reopenCount());
    }
}
