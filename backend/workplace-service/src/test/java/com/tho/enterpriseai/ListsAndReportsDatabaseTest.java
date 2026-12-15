package com.tho.enterpriseai;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveResponse;
import com.tho.enterpriseai.leave.LeaveRequestEntity;
import com.tho.enterpriseai.leave.LeaveService;
import com.tho.enterpriseai.report.ReportService;
import com.tho.enterpriseai.ticket.TicketDtos.TicketResponse;
import com.tho.enterpriseai.ticket.TicketEntity;
import com.tho.enterpriseai.ticket.TicketRepository.QueueCounts;
import com.tho.enterpriseai.ticket.TicketService;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.domain.PageRequest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.when;

/**
 * Who sees what in the lists and reports. The rules are queries, so they are checked
 * on a real PostgreSQL (SERVICE_DB_TESTS=true, see ServiceStartsTest); every test
 * rolls back.
 */
@SpringBootTest
@Transactional
@EnabledIfEnvironmentVariable(named = "SERVICE_DB_TESTS", matches = "true")
class ListsAndReportsDatabaseTest {

    private static final UUID SALES = UUID.randomUUID();
    private static final UUID IT = UUID.randomUUID();

    @Autowired
    private EntityManager db;
    @Autowired
    private LeaveService leaves;
    @Autowired
    private TicketService tickets;
    @Autowired
    private ReportService reports;
    @MockitoBean
    private CurrentAccount currentAccount;

    private User admin;
    private User head;
    private User manager;
    private User mine;
    private User otherTeam;
    private User support;

    @BeforeEach
    void people() {
        admin = person("Quản trị", "ADMIN", null, null, null);
        head = person("Trưởng phòng", "MANAGER", null, null, null);
        manager = person("Hà", "MANAGER", null, SALES, head);
        mine = person("An", "EMPLOYEE", manager, SALES, head);
        otherTeam = person("Bình", "EMPLOYEE", head, IT, null);
        support = person("Long", "IT_SUPPORT", head, IT, null);
    }

    private User person(String name, String role, User manager, UUID departmentId, User departmentHead) {
        User user = User.builder().id(UUID.randomUUID()).fullName(name).email(UUID.randomUUID() + "@congty.vn")
                .role(role).active(true).managerId(manager == null ? null : manager.getId())
                .departmentId(departmentId)
                .department(SALES.equals(departmentId) ? "Phòng Kinh doanh" : IT.equals(departmentId) ? "Phòng CNTT" : null)
                .departmentHeadId(departmentHead == null ? null : departmentHead.getId())
                .createdAt(LocalDateTime.parse("2031-01-01T08:00:00")).build();
        db.persist(user);
        return user;
    }

    private LeaveRequestEntity leave(User owner, String status, double days, double unpaid, User approver) {
        LocalDateTime created = LocalDateTime.parse("2031-10-01T08:00:00");
        LeaveRequestEntity leave = LeaveRequestEntity.builder().user(owner).status(status)
                .startDate(LocalDate.parse("2031-10-06")).endDate(LocalDate.parse("2031-10-10"))
                .totalDays(days).unpaidDays(unpaid).reason("việc riêng").createdAt(created).approver(approver)
                .decidedAt(approver == null ? null : created.plusHours(6)).build();
        db.persist(leave);
        return leave;
    }

    private TicketEntity ticket(String title, User requester, User assignee, String category, String aiCategory,
                                String priority, String status, Integer hoursToResolve) {
        LocalDateTime created = LocalDateTime.parse("2031-10-01T08:00:00");
        TicketEntity ticket = TicketEntity.builder().ticketCode("T-" + UUID.randomUUID().toString().substring(0, 20))
                .requester(requester).assignee(assignee).title(title).description("mô tả").category(category)
                .aiCategory(aiCategory).priority(priority).aiPriority(priority).status(status).createdAt(created)
                .resolvedAt(hoursToResolve == null ? null : created.plusHours(hoursToResolve)).build();
        db.persist(ticket);
        return ticket;
    }

    private void signIn(User user) {
        db.flush();
        when(currentAccount.user()).thenReturn(user);
    }

    @Test
    void aManagerListsAndCountsOnlyTheRequestsTheyDecideOn() {
        LeaveRequestEntity ours = leave(mine, "PENDING", 3, 0, null);
        leave(mine, "APPROVED", 2, 0, manager);
        leave(otherTeam, "PENDING", 5, 0, null);
        leave(manager, "PENDING", 1, 0, null);
        signIn(manager);

        PageResponse<LeaveResponse> pending =
                leaves.list(false, List.of("PENDING"), null, null, PageRequest.of(0, 10));
        assertEquals(List.of(ours.getId()), pending.content().stream().map(LeaveResponse::id).toList());
        assertEquals(new LeaveService.Counts(1, 3, 1, 0), leaves.counts());
        assertEquals(1, leaves.list(true, null, null, null, PageRequest.of(0, 10)).totalElements());

        signIn(admin);
        assertEquals(2, leaves.list(false, null, mine.getId(), SALES, PageRequest.of(0, 1)).totalElements());
    }

    @Test
    void anEmployeeSeesTheirOwnTicketsAndTheItQueueStartsWithTheMostUrgentOpenOne() {
        ticket("Máy in", mine, null, "HARDWARE", null, "LOW", "OPEN", null);
        ticket("VPN hỏng", otherTeam, support, "NETWORK", null, "URGENT", "IN_PROGRESS", null);
        ticket("VPN cũ", otherTeam, support, "NETWORK", null, "URGENT", "CLOSED", 2);

        signIn(mine);
        assertEquals(List.of("Máy in"), titles(tickets.list(false, null, null, null, 0, 10)));

        signIn(support);
        List<String> queue = titles(tickets.list(false, null, null, null, 0, 200));
        assertEquals(List.of("VPN hỏng", "Máy in", "VPN cũ"),
                queue.stream().filter(title -> !title.startsWith("IT-")).toList());
        assertEquals(List.of("VPN hỏng"), titles(tickets.list(false, List.of("OPEN", "IN_PROGRESS"), "URGENT", "vpn", 0, 10)));
        assertEquals(new QueueCounts(1, 1, 1, 1, 1), tickets.queueCounts());
    }

    private static List<String> titles(PageResponse<TicketResponse> page) {
        return page.content().stream().map(TicketResponse::title).toList();
    }

    @Test
    void aManagerReportsOnTheirTeamAndTheHeadOnTheWholeDepartment() {
        leave(mine, "APPROVED", 5, 1, manager);
        leave(mine, "PENDING", 2, 0, null);
        leave(otherTeam, "APPROVED", 3, 0, head);
        ticket("a", mine, null, "NETWORK", "NETWORK", "URGENT", "OPEN", null);
        ticket("b", mine, null, "ACCOUNT", "NETWORK", "HIGH", "RESOLVED", 4);
        ticket("c", otherTeam, null, "HARDWARE", "HARDWARE", "LOW", "CLOSED", 8);

        signIn(manager);
        ReportService.Summary team = reports.summary(2031, null);
        assertEquals("TEAM", team.scope());
        assertEquals(1L, team.leave().byStatus().get("APPROVED"));       // the other team's request is left out
        assertEquals(5.0, team.leave().approvedDays());
        assertEquals(1.0, team.leave().unpaidDays());
        assertEquals(6.0, team.leave().averageDecisionHours());
        assertEquals(6.0, team.tickets().averageResolutionHours());
        assertEquals(1L, team.tickets().openUrgent());
        assertEquals(0.667, team.tickets().aiCategoryAgreement());
        assertEquals(1L, team.tickets().reclassified());
        PageResponse<ReportService.EmployeeLeave> people = reports.employees(2031, null, "", 0, 10);
        assertEquals(1, people.totalElements());
        assertEquals(8.0, people.content().get(0).remainingDays());      // 12 - 4 paid days

        signIn(head);   // manages Bình and Long directly, and heads the sales department (Hà, An)
        assertEquals(4, reports.employees(2031, null, null, 0, 10).totalElements());
        assertEquals(8.0, reports.summary(2031, null).leave().approvedDays());
        assertEquals(List.of("Phòng Kinh doanh"), reports.summary(2031, SALES).departments().stream()
                .map(ReportService.DepartmentFigures::department).toList());
        assertEquals(2L, reports.summary(2031, SALES).departments().get(0).tickets());
        assertEquals(1, reports.employees(2031, SALES, "an", 0, 10).totalElements());
    }

    @Test
    void aYearWithoutDataIsAllZerosAndEmployeesHaveNoReport() {
        signIn(manager);
        ReportService.Summary empty = reports.summary(2001, null);
        assertEquals(0L, empty.leave().byStatus().get("PENDING"));
        assertEquals(null, empty.leave().averageDecisionHours());
        assertEquals(null, empty.tickets().aiCategoryAgreement());

        signIn(mine);
        assertThrows(ApiException.class, () -> reports.summary(2031, null));
        assertThrows(ApiException.class, () -> leaves.counts());
    }
}
