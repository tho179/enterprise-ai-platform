package com.tho.enterpriseai.report;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.leave.LeaveRequestEntity;
import com.tho.enterpriseai.leave.LeaveRequestRepository;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.ticket.TicketEntity;
import com.tho.enterpriseai.ticket.TicketRepository;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class ReportServiceTest {

    private final Clock clock = Clock.fixed(Instant.parse("2026-11-23T03:00:00Z"), ZoneId.of("Asia/Ho_Chi_Minh"));
    private final LeaveRequestRepository leaves = mock(LeaveRequestRepository.class);
    private final TicketRepository tickets = mock(TicketRepository.class);
    private final UserRepository users = mock(UserRepository.class);
    private final CurrentAccount currentUser = mock(CurrentAccount.class);
    private final ReportService service = new ReportService(leaves, tickets, users, currentUser, 12, clock);

    private final User manager = user("Hà", "MANAGER", null);
    private final User mine = user("A", "EMPLOYEE", manager.getId());
    private final User otherManager = user("K", "MANAGER", manager.getId());
    private final User otherTeam = user("B", "EMPLOYEE", otherManager.getId());

    private static User user(String name, String role, UUID managerId) {
        return User.builder().id(UUID.randomUUID()).fullName(name).email(name + "@x.vn").role(role).active(true)
                .managerId(managerId).build();
    }

    private static LeaveRequestEntity leave(User owner, String status, double days, double unpaid, User approver) {
        LocalDateTime created = LocalDateTime.parse("2026-10-01T08:00:00");
        return LeaveRequestEntity.builder().id(UUID.randomUUID()).user(owner).status(status)
                .startDate(LocalDate.parse("2026-10-05")).endDate(LocalDate.parse("2026-10-09"))
                .totalDays(days).unpaidDays(unpaid).reason("r").createdAt(created).approver(approver)
                .decidedAt(approver == null ? null : created.plusHours(6)).build();
    }

    private static TicketEntity ticket(String category, String aiCategory, String priority, String status, Integer hoursToResolve) {
        LocalDateTime created = LocalDateTime.parse("2026-10-01T08:00:00");
        return TicketEntity.builder().id(UUID.randomUUID()).category(category).aiCategory(aiCategory)
                .priority(priority).aiPriority(priority).status(status).createdAt(created)
                .resolvedAt(hoursToResolve == null ? null : created.plusHours(hoursToResolve)).build();
    }

    @Test
    void aManagerSeesTheirTeamsLeaveAndTheTicketFigures() {
        when(currentUser.user()).thenReturn(manager);
        when(users.findAll()).thenReturn(List.of(manager, otherManager, mine, otherTeam));
        when(leaves.findAllByOrderByCreatedAtDesc()).thenReturn(List.of(
                leave(mine, "APPROVED", 5, 1, manager),
                leave(mine, "PENDING", 2, 0, null),
                leave(otherTeam, "APPROVED", 3, 0, manager)));
        when(tickets.findAllByOrderByCreatedAtDesc()).thenReturn(List.of(
                ticket("NETWORK", "NETWORK", "URGENT", "OPEN", null),
                ticket("ACCOUNT", "NETWORK", "HIGH", "RESOLVED", 4),
                ticket("HARDWARE", "HARDWARE", "LOW", "CLOSED", 8)));

        ReportService.Summary summary = service.summary(null);

        assertEquals(2026, summary.year());
        assertEquals("TEAM", summary.scope());
        assertEquals(1L, summary.leave().byStatus().get("APPROVED"));     // the other team's request is left out
        assertEquals(5.0, summary.leave().approvedDays());
        assertEquals(1.0, summary.leave().unpaidDays());
        assertEquals(6.0, summary.leave().averageDecisionHours());
        ReportService.EmployeeLeave a = summary.leave().employees().get(0);
        assertEquals("A", a.fullName());
        assertEquals(8.0, a.remainingDays());                            // 12 - 4 paid days

        assertEquals(6.0, summary.tickets().averageResolutionHours());
        assertEquals(1L, summary.tickets().openUrgent());
        assertEquals(0.667, summary.tickets().aiCategoryAgreement());
        assertEquals(1L, summary.tickets().reclassified());
    }

    @Test
    void reportsOfALockedManagerGoToTheAdministratorsNotOtherManagers() {
        // Their manager was locked, so the administrators decide their leave
        // (LeaveService.mayDecide); another team's manager does not see them.
        User locked = user("D", "MANAGER", null);
        locked.setActive(false);
        User stranded = user("E", "EMPLOYEE", locked.getId());
        when(currentUser.user()).thenReturn(manager);
        when(users.findAll()).thenReturn(List.of(manager, locked, stranded));
        when(leaves.findAllByOrderByCreatedAtDesc()).thenReturn(List.of(leave(stranded, "PENDING", 2, 0, null)));
        when(tickets.findAllByOrderByCreatedAtDesc()).thenReturn(List.of());

        ReportService.Summary summary = service.summary(null);

        assertEquals(0L, summary.leave().byStatus().getOrDefault("PENDING", 0L));
    }

    @Test
    void employeesHaveNoReport() {
        when(currentUser.user()).thenReturn(mine);
        assertThrows(ApiException.class, () -> service.summary(null));
    }
}
