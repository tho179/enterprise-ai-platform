package com.tho.enterpriseai.report;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.report.ReportQueries.Scope;
import com.tho.enterpriseai.report.ReportQueries.StatusRow;
import com.tho.enterpriseai.report.ReportQueries.TicketFigures;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.LocalDate;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Figures for the managers' report page, for one year and optionally one
 * department: the leave of the people a manager leads, directly or as head of
 * their department (an administrator: everyone), and the IT tickets.
 */
@Service
public class ReportService {

    private static final List<String> LEAVE_STATUSES = List.of("PENDING", "APPROVED", "REJECTED", "CANCELLED");
    private static final List<String> TICKET_STATUSES = List.of("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REOPENED");
    private static final List<String> CATEGORIES = List.of("NETWORK", "HARDWARE", "SOFTWARE", "ACCOUNT", "OTHER");
    private static final List<String> PRIORITIES = List.of("URGENT", "HIGH", "MEDIUM", "LOW");
    private static final int MAX_PAGE = 100;

    public record EmployeeLeave(UUID userId, String fullName, String department, double approvedDays, double unpaidDays,
                                double pendingDays, double remainingDays, int requests) {
    }

    public record DepartmentFigures(UUID departmentId, String department, long employees, double approvedLeaveDays,
                                    long pendingLeaveRequests, long tickets) {
    }

    public record LeaveSummary(Map<String, Long> byStatus, double approvedDays, double unpaidDays,
                               Double averageDecisionHours) {
    }

    public record TicketSummary(Map<String, Long> byStatus, Map<String, Long> byCategory, Map<String, Long> byPriority,
                                Double averageResolutionHours, long openUrgent,
                                long aiProposals, Double aiCategoryAgreement, long reclassified) {
    }

    public record Summary(int year, String scope, LeaveSummary leave, TicketSummary tickets,
                          List<DepartmentFigures> departments) {
    }

    private final ReportQueries queries;
    private final CurrentAccount currentAccount;
    private final double daysPerYear;
    private final Clock clock;

    public ReportService(
            ReportQueries queries,
            CurrentAccount currentAccount,
            @Value("${app.leave-days-per-year:12}") double daysPerYear,
            Clock clock
    ) {
        this.queries = queries;
        this.currentAccount = currentAccount;
        this.daysPerYear = daysPerYear;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public Summary summary(Integer year, UUID departmentId) {
        Scope scope = scope(year, departmentId);
        return new Summary(scope.year(), scope.everyone() ? "ALL" : "TEAM", leaveSummary(scope), ticketSummary(scope),
                queries.departments(scope));
    }

    @Transactional(readOnly = true)
    public PageResponse<EmployeeLeave> employees(Integer year, UUID departmentId, String q, int page, int size) {
        Scope scope = scope(year, departmentId);
        int pageNumber = Math.max(0, page);
        int pageSize = Math.max(1, Math.min(size, MAX_PAGE));
        return new PageResponse<>(queries.employees(scope, q, daysPerYear, pageNumber, pageSize),
                queries.countEmployees(scope, q), pageNumber, pageSize);
    }

    private Scope scope(Integer year, UUID departmentId) {
        User viewer = currentAccount.user();
        boolean admin = "ADMIN".equals(viewer.getRole());
        if (!admin && !"MANAGER".equals(viewer.getRole())) {
            throw ApiException.forbidden("Chỉ Quản lý và Quản trị viên xem được báo cáo.");
        }
        return new Scope(viewer.getId(), admin, departmentId, year == null ? LocalDate.now(clock).getYear() : year);
    }

    private LeaveSummary leaveSummary(Scope scope) {
        Map<String, Long> byStatus = new LinkedHashMap<>();
        LEAVE_STATUSES.forEach(status -> byStatus.put(status, 0L));
        double approvedDays = 0;
        double unpaidDays = 0;
        for (StatusRow row : queries.leaveByStatus(scope)) {
            byStatus.put(row.status(), row.requests());
            if ("APPROVED".equals(row.status())) {
                approvedDays = row.days();
                unpaidDays = row.unpaidDays();
            }
        }
        return new LeaveSummary(byStatus, approvedDays, unpaidDays, queries.averageDecisionHours(scope));
    }

    private TicketSummary ticketSummary(Scope scope) {
        TicketFigures figures = queries.ticketFigures(scope);
        // How often the AI's proposed category is the one the ticket ends with
        // (after the employee's choice and any reclassification by IT).
        Double agreement = figures.aiProposals() == 0 ? null
                : Math.round(1000.0 * figures.aiAgreeing() / figures.aiProposals()) / 1000.0;
        return new TicketSummary(
                inOrder(TICKET_STATUSES, queries.ticketsBy("status", scope)),
                inOrder(CATEGORIES, queries.ticketsBy("category", scope)),
                inOrder(PRIORITIES, queries.ticketsBy("priority", scope)),
                figures.averageResolutionHours(), figures.openUrgent(), figures.aiProposals(), agreement,
                figures.reclassified());
    }

    private static Map<String, Long> inOrder(List<String> order, Map<String, Long> counts) {
        Map<String, Long> ordered = new LinkedHashMap<>();
        order.forEach(value -> ordered.put(value, counts.getOrDefault(value, 0L)));
        return ordered;
    }
}
