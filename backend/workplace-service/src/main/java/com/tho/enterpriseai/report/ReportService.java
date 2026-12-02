package com.tho.enterpriseai.report;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.leave.LeaveRequestEntity;
import com.tho.enterpriseai.leave.LeaveRequestRepository;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.ticket.TicketEntity;
import com.tho.enterpriseai.ticket.TicketRepository;
import com.tho.enterpriseai.user.ManagerRules;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.Duration;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.OptionalDouble;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Figures for the managers' report page: the leave of the people a manager
 * approves for (an admin: everyone) and the company's IT tickets, for one year.
 */
@Service
public class ReportService {

    private static final List<String> LEAVE_STATUSES = List.of("PENDING", "APPROVED", "REJECTED", "CANCELLED");
    private static final List<String> TICKET_STATUSES = List.of("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REOPENED");
    private static final List<String> CATEGORIES = List.of("NETWORK", "HARDWARE", "SOFTWARE", "ACCOUNT", "OTHER");
    private static final List<String> PRIORITIES = List.of("URGENT", "HIGH", "MEDIUM", "LOW");

    public record EmployeeLeave(UUID userId, String fullName, double approvedDays, double unpaidDays,
                                double pendingDays, double remainingDays, int requests) {
    }

    public record LeaveSummary(Map<String, Long> byStatus, double approvedDays, double unpaidDays,
                               Double averageDecisionHours, List<EmployeeLeave> employees) {
    }

    public record TicketSummary(Map<String, Long> byStatus, Map<String, Long> byCategory, Map<String, Long> byPriority,
                                Double averageResolutionHours, long openUrgent,
                                long aiProposals, Double aiCategoryAgreement, long reclassified) {
    }

    public record Summary(int year, String scope, LeaveSummary leave, TicketSummary tickets) {
    }

    private final LeaveRequestRepository leaves;
    private final TicketRepository tickets;
    private final UserRepository users;
    private final CurrentAccount currentAccount;
    private final double daysPerYear;
    private final Clock clock;

    public ReportService(
            LeaveRequestRepository leaves,
            TicketRepository tickets,
            UserRepository users,
            CurrentAccount currentAccount,
            @Value("${app.leave-days-per-year:12}") double daysPerYear,
            Clock clock
    ) {
        this.leaves = leaves;
        this.tickets = tickets;
        this.users = users;
        this.currentAccount = currentAccount;
        this.daysPerYear = daysPerYear;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public Summary summary(Integer requestedYear) {
        User viewer = currentAccount.user();
        boolean admin = "ADMIN".equals(viewer.getRole());
        if (!admin && !"MANAGER".equals(viewer.getRole())) {
            throw ApiException.forbidden("Chỉ Quản lý và Quản trị viên xem được báo cáo.");
        }
        int year = requestedYear == null ? LocalDate.now(clock).getYear() : requestedYear;

        // A manager reports on the people they approve for: their direct reports,
        // and those without a manager who can still decide (none set, or locked or
        // demoted), whose requests any manager may decide. Same rule as LeaveService.
        List<User> everyone = users.findAll();
        Map<UUID, User> byId = everyone.stream().collect(Collectors.toMap(User::getId, user -> user));
        List<User> team = everyone.stream()
                .filter(user -> !user.getId().equals(viewer.getId()))
                .filter(user -> admin || viewer.getId().equals(user.getManagerId())
                        || (!ManagerRules.hasEffectiveManager(user, byId)
                            && Set.of("EMPLOYEE", "IT_SUPPORT", "MANAGER").contains(user.getRole())))
                .toList();
        Set<UUID> teamIds = team.stream().map(User::getId).collect(Collectors.toSet());

        List<LeaveRequestEntity> yearLeaves = leaves.findAllByOrderByCreatedAtDesc().stream()
                .filter(leave -> leave.getStartDate().getYear() == year)
                .filter(leave -> teamIds.contains(leave.getUser().getId()))
                .toList();
        List<TicketEntity> yearTickets = tickets.findAllByOrderByCreatedAtDesc().stream()
                .filter(ticket -> ticket.getCreatedAt().getYear() == year)
                .toList();

        return new Summary(year, admin ? "ALL" : "TEAM", leaveSummary(yearLeaves, team), ticketSummary(yearTickets));
    }

    LeaveSummary leaveSummary(List<LeaveRequestEntity> rows, List<User> team) {
        Map<String, Long> byStatus = countBy(rows, LeaveRequestEntity::getStatus, LEAVE_STATUSES);
        List<LeaveRequestEntity> approved = rows.stream().filter(leave -> "APPROVED".equals(leave.getStatus())).toList();
        double approvedDays = approved.stream().mapToDouble(LeaveRequestEntity::getTotalDays).sum();
        double unpaidDays = approved.stream().mapToDouble(LeaveRequestEntity::getUnpaidDays).sum();
        OptionalDouble decisionHours = rows.stream()
                .filter(leave -> leave.getApprover() != null && leave.getDecidedAt() != null)
                .mapToDouble(leave -> hours(leave.getCreatedAt(), leave.getDecidedAt()))
                .average();

        List<EmployeeLeave> employees = new ArrayList<>();
        for (User user : team) {
            List<LeaveRequestEntity> own = rows.stream().filter(leave -> leave.getUser().getId().equals(user.getId())).toList();
            double paid = sum(own, "APPROVED", true);
            employees.add(new EmployeeLeave(user.getId(), user.getFullName(), sum(own, "APPROVED", false),
                    own.stream().filter(leave -> "APPROVED".equals(leave.getStatus()))
                            .mapToDouble(LeaveRequestEntity::getUnpaidDays).sum(),
                    sum(own, "PENDING", false), Math.max(0, daysPerYear - paid), own.size()));
        }
        employees.sort(Comparator.comparingDouble(EmployeeLeave::approvedDays).reversed()
                .thenComparing(EmployeeLeave::fullName));
        return new LeaveSummary(byStatus, approvedDays, unpaidDays, round(decisionHours), employees);
    }

    TicketSummary ticketSummary(List<TicketEntity> rows) {
        OptionalDouble resolutionHours = rows.stream()
                .filter(ticket -> ticket.getResolvedAt() != null)
                .mapToDouble(ticket -> hours(ticket.getCreatedAt(), ticket.getResolvedAt()))
                .average();
        long openUrgent = rows.stream()
                .filter(ticket -> "URGENT".equals(ticket.getPriority()))
                .filter(ticket -> !Set.of("RESOLVED", "CLOSED").contains(ticket.getStatus()))
                .count();
        // How often the AI's proposed category is the one the ticket ends with
        // (after the employee's choice and any reclassification by IT).
        List<TicketEntity> proposed = rows.stream()
                .filter(ticket -> ticket.getAiCategory() != null && !"UNCLASSIFIED".equals(ticket.getAiCategory()))
                .toList();
        long agreeing = proposed.stream().filter(ticket -> ticket.getAiCategory().equals(ticket.getCategory())).count();
        long reclassified = proposed.stream()
                .filter(ticket -> !ticket.getAiCategory().equals(ticket.getCategory())
                        || (ticket.getAiPriority() != null && !ticket.getAiPriority().equals(ticket.getPriority())))
                .count();
        return new TicketSummary(
                countBy(rows, TicketEntity::getStatus, TICKET_STATUSES),
                countBy(rows, TicketEntity::getCategory, CATEGORIES),
                countBy(rows, TicketEntity::getPriority, PRIORITIES),
                round(resolutionHours),
                openUrgent,
                proposed.size(),
                proposed.isEmpty() ? null : Math.round(1000.0 * agreeing / proposed.size()) / 1000.0,
                reclassified);
    }

    private static <T> Map<String, Long> countBy(List<T> rows, java.util.function.Function<T, String> key, List<String> order) {
        Map<String, Long> counts = new LinkedHashMap<>();
        order.forEach(value -> counts.put(value, 0L));
        rows.forEach(row -> counts.merge(key.apply(row), 1L, Long::sum));
        return counts;
    }

    private static double sum(List<LeaveRequestEntity> rows, String status, boolean paidOnly) {
        return rows.stream().filter(leave -> status.equals(leave.getStatus()))
                .mapToDouble(leave -> paidOnly ? leave.getTotalDays() - leave.getUnpaidDays() : leave.getTotalDays())
                .sum();
    }

    private static double hours(LocalDateTime from, LocalDateTime to) {
        return Duration.between(from, to).toMinutes() / 60.0;
    }

    private static Double round(OptionalDouble value) {
        return value.isPresent() ? Math.round(value.getAsDouble() * 10) / 10.0 : null;
    }
}
