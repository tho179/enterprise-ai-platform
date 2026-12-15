package com.tho.enterpriseai.leave;

import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.feed.WorkFeed;
import com.tho.enterpriseai.holiday.HolidayCalendar;
import com.tho.enterpriseai.holiday.PublicHoliday;
import com.tho.enterpriseai.holiday.PublicHolidayRepository;
import com.tho.enterpriseai.leave.LeaveDtos.CreateLeaveRequest;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveResponse;
import com.tho.enterpriseai.notification.NotificationService;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class LeaveServiceTest {

    // "Today" is Monday 2026-11-23 for every test.
    private final Clock clock = Clock.fixed(Instant.parse("2026-11-23T03:00:00Z"), ZoneId.of("Asia/Ho_Chi_Minh"));

    private final LeaveRequestRepository repository = mock(LeaveRequestRepository.class);
    private final CurrentAccount currentUser = mock(CurrentAccount.class);
    private final NotificationService notifications = mock(NotificationService.class);
    private final ApprovalLog approvals = mock(ApprovalLog.class);
    private final PublicHolidayRepository holidays = mock(PublicHolidayRepository.class);
    private final WorkFeed workFeed = mock(WorkFeed.class);
    private final HolidayCalendar calendar = new HolidayCalendar(holidays, workFeed, clock);
    private final LeaveService service =
            new LeaveService(repository, currentUser, notifications, approvals, calendar, workFeed, 12, clock);

    private final User manager = user("Trần Thu Hà", "MANAGER", null);
    private final User otherManager = user("Đỗ Minh K", "MANAGER", null);
    private final User employee = user("Nguyễn Văn A", "EMPLOYEE", manager.getId());

    private static User user(String name, String role, UUID managerId) {
        return User.builder().id(UUID.randomUUID()).fullName(name).email(UUID.randomUUID() + "@congty.vn")
                .role(role).active(true).managerId(managerId).build();
    }

    @BeforeEach
    void setUp() {
        when(repository.save(any())).thenAnswer(call -> {
            LeaveRequestEntity leave = call.getArgument(0);
            leave.setId(UUID.randomUUID());
            return leave;
        });
        // Like NotificationService.approversOf: the direct manager, or the administrators when there is none.
        lenient().when(notifications.approversOf(any())).thenAnswer(call -> {
            User of = call.getArgument(0);
            if (manager.getId().equals(of.getManagerId())) return List.of(manager);
            if (otherManager.getId().equals(of.getManagerId())) return List.of(otherManager);
            return List.of();
        });
    }

    private CreateLeaveRequest request(String start, String end, Boolean acceptUnpaid) {
        return new CreateLeaveRequest(LocalDate.parse(start), LocalDate.parse(end), 99.0, "Việc gia đình", acceptUnpaid);
    }

    private LeaveRequestEntity pendingOf(User owner) {
        LeaveRequestEntity leave = LeaveRequestEntity.builder().id(UUID.randomUUID()).user(owner)
                .startDate(LocalDate.parse("2026-12-01")).endDate(LocalDate.parse("2026-12-02"))
                .totalDays(2).reason("r").status(LeaveRequestEntity.PENDING).createdAt(LocalDateTime.now(clock)).build();
        when(repository.findById(leave.getId())).thenReturn(Optional.of(leave));
        return leave;
    }

    @Test
    void weekendsAreNotCounted() {
        // Friday 4 Dec to Monday 7 Dec 2026: Friday and Monday.
        assertEquals(2, calendar.workingDays(LocalDate.parse("2026-12-04"), LocalDate.parse("2026-12-07")));
        assertEquals(5, calendar.workingDays(LocalDate.parse("2026-11-30"), LocalDate.parse("2026-12-06")));
        assertEquals(0, calendar.workingDays(LocalDate.parse("2026-12-05"), LocalDate.parse("2026-12-06")));
    }

    @Test
    void publicHolidaysCostNoLeave() {
        when(currentUser.user()).thenReturn(employee);
        when(holidays.findByDayBetweenOrderByDay(LocalDate.parse("2027-04-29"), LocalDate.parse("2027-05-04")))
                .thenReturn(List.of(new PublicHoliday(LocalDate.parse("2027-04-30"), "Ngày Chiến thắng"),
                        new PublicHoliday(LocalDate.parse("2027-05-03"), "Ngày Quốc tế Lao động (nghỉ bù)")));

        // Thursday 29 Apr to Tuesday 4 May 2027: only Thursday and Tuesday are worked.
        assertEquals(2.0, service.create(request("2027-04-29", "2027-05-04", null)).totalDays());
    }

    @Test
    void theServerCountsWorkingDaysAndNotifiesTheDirectManager() {
        when(currentUser.user()).thenReturn(employee);

        LeaveResponse created = service.create(request("2026-12-04", "2026-12-08", null));

        assertEquals(3.0, created.totalDays());          // Fri, Mon, Tue; not the 99 the client sent
        assertEquals(0.0, created.unpaidDays());
        assertEquals("PENDING", created.status());
        verify(notifications).notifyUser(eq(manager.getId()), eq("Đơn nghỉ phép mới chờ duyệt"), anyString(), eq("/approvals"));
    }

    @Test
    void aWeekendOnlyRequestIsRefused() {
        when(currentUser.user()).thenReturn(employee);
        assertEquals("LEAVE_NO_WORKING_DAY",
                assertThrows(ApiException.class, () -> service.create(request("2026-12-05", "2026-12-06", null))).getCode());
    }

    @Test
    void goingOverTheAllowanceNeedsTheEmployeesConsentAndIsThenUnpaid() {
        when(currentUser.user()).thenReturn(employee);
        // 10 paid days approved, 1 pending: 1 day left to ask for.
        when(repository.sumDays(eq(employee.getId()), eq(Set.of("APPROVED")), any(), any())).thenReturn(10.0);
        when(repository.sumDays(eq(employee.getId()), eq(Set.of("PENDING")), any(), any())).thenReturn(1.0);

        ApiException warning = assertThrows(ApiException.class,
                () -> service.create(request("2026-12-01", "2026-12-03", false)));
        assertEquals("LEAVE_EXCEEDS_BALANCE", warning.getCode());
        assertTrue(warning.getMessage().contains("vượt 2 ngày"));
        verify(repository, never()).save(any());

        LeaveResponse created = service.create(request("2026-12-01", "2026-12-03", true));
        assertEquals(3.0, created.totalDays());
        assertEquals(2.0, created.unpaidDays());
    }

    @Test
    void overlappingRequestsAreRefused() {
        when(currentUser.user()).thenReturn(employee);
        when(repository.overlaps(eq(employee.getId()), any(), any(), any())).thenReturn(true);
        ApiException error = assertThrows(ApiException.class, () -> service.create(request("2026-12-01", "2026-12-01", null)));
        assertEquals(HttpStatus.CONFLICT, error.getStatus());
    }

    @Test
    void pastDatesAndReversedRangesAreRefused() {
        when(currentUser.user()).thenReturn(employee);
        assertEquals("LEAVE_IN_PAST",
                assertThrows(ApiException.class, () -> service.create(request("2026-11-20", "2026-11-24", null))).getCode());
        assertEquals("LEAVE_INVALID_RANGE",
                assertThrows(ApiException.class, () -> service.create(request("2026-12-05", "2026-12-01", null))).getCode());
    }

    @Test
    void theDirectManagerApprovesTheDecisionIsLoggedAndTheEmployeeNotified() {
        LeaveRequestEntity leave = pendingOf(employee);
        when(currentUser.user()).thenReturn(manager);

        LeaveResponse approved = service.approve(leave.getId(), "Đã sắp xếp bàn giao");

        assertEquals("APPROVED", approved.status());
        assertEquals("Trần Thu Hà", approved.approverName());
        verify(approvals).record("LEAVE", leave.getId(), manager, "APPROVED", "Đã sắp xếp bàn giao");
        verify(notifications).notifyUser(eq(employee.getId()), eq("Đơn nghỉ phép đã được duyệt"), anyString(), eq("/leave"));
    }

    @Test
    void anotherManagerCannotDecideForSomeoneElsesReport() {
        LeaveRequestEntity leave = pendingOf(employee);
        when(currentUser.user()).thenReturn(otherManager);
        assertEquals(HttpStatus.FORBIDDEN,
                assertThrows(ApiException.class, () -> service.approve(leave.getId(), "")).getStatus());
    }

    @Test
    void whenTheDirectManagerIsLockedAnAdministratorDecidesNotAnotherTeamsManager() {
        // The direct manager's account was locked: the request goes to the
        // administrators (approversOf); a manager of another team gets 403.
        User lockedManager = user("Bùi Văn D", "MANAGER", null);
        lockedManager.setActive(false);
        User stranded = user("Hoàng E", "EMPLOYEE", lockedManager.getId());
        LeaveRequestEntity leave = pendingOf(stranded);

        when(currentUser.user()).thenReturn(otherManager);
        assertEquals(HttpStatus.FORBIDDEN,
                assertThrows(ApiException.class, () -> service.approve(leave.getId(), null)).getStatus());

        when(currentUser.user()).thenReturn(user("Admin", "ADMIN", null));
        assertEquals("APPROVED", service.approve(leave.getId(), null).status());
    }

    @Test
    void anEmployeeNeverDecidesEvenWithoutAManager() {
        User lockedManager = user("Bùi Văn D", "MANAGER", null);
        lockedManager.setActive(false);
        User stranded = user("Hoàng E", "EMPLOYEE", lockedManager.getId());
        User colleague = user("Lê F", "EMPLOYEE", null);
        LeaveRequestEntity leave = pendingOf(stranded);
        when(currentUser.user()).thenReturn(colleague);

        assertEquals(HttpStatus.FORBIDDEN,
                assertThrows(ApiException.class, () -> service.approve(leave.getId(), null)).getStatus());
    }

    @Test
    void whoMayDecide() {
        User admin = user("Admin", "ADMIN", null);
        User orphan = user("Lê B", "EMPLOYEE", null);
        assertTrue(LeaveService.canDecide(manager, employee));
        assertFalse(LeaveService.canDecide(otherManager, employee));
        assertFalse(LeaveService.canDecide(otherManager, orphan));   // no manager set: administrators only
        assertTrue(LeaveService.canDecide(admin, orphan));
        assertTrue(LeaveService.canDecide(admin, employee));
        assertFalse(LeaveService.canDecide(employee, orphan));
        assertFalse(LeaveService.canDecide(manager, manager));
    }

    @Test
    void aDecidedRequestCannotBeDecidedAgain() {
        LeaveRequestEntity leave = pendingOf(employee);
        leave.setStatus(LeaveRequestEntity.REJECTED);
        when(currentUser.user()).thenReturn(manager);
        assertEquals("LEAVE_STATE_CHANGED",
                assertThrows(ApiException.class, () -> service.approve(leave.getId(), "")).getCode());
    }

    @Test
    void nobodyApprovesTheirOwnRequest() {
        LeaveRequestEntity own = pendingOf(manager);
        when(currentUser.user()).thenReturn(manager);
        assertEquals(HttpStatus.FORBIDDEN,
                assertThrows(ApiException.class, () -> service.approve(own.getId(), "")).getStatus());
    }

    @Test
    void rejectingNeedsAReason() {
        assertEquals("LEAVE_REASON_REQUIRED",
                assertThrows(ApiException.class, () -> service.reject(UUID.randomUUID(), " ")).getCode());
    }

    @Test
    void onlyTheOwnerCancelsAndACancelledRequestStaysCancelled() {
        LeaveRequestEntity leave = pendingOf(employee);

        when(currentUser.user()).thenReturn(manager);
        assertThrows(ApiException.class, () -> service.cancel(leave.getId()));

        when(currentUser.user()).thenReturn(employee);
        assertEquals("CANCELLED", service.cancel(leave.getId()).status());
        verify(approvals).record(eq("LEAVE"), eq(leave.getId()), eq(employee), eq("CANCELLED"), isNull());
        // Nobody had planned around a request still waiting: the manager is not told.
        verify(notifications, never()).notifyUser(any(), anyString(), anyString(), anyString());
        assertEquals("LEAVE_STATE_CHANGED",
                assertThrows(ApiException.class, () -> service.cancel(leave.getId())).getCode());
    }

    @Test
    void anApprovedRequestIsCancelledBeforeItStartsAndTheManagerIsTold() {
        LeaveRequestEntity leave = pendingOf(employee);
        LocalDateTime decidedAt = LocalDateTime.now(clock).minusDays(1);
        leave.setStatus(LeaveRequestEntity.APPROVED);
        leave.setApprover(manager);
        leave.setDecidedAt(decidedAt);
        when(currentUser.user()).thenReturn(employee);

        LeaveResponse cancelled = service.cancel(leave.getId());

        assertEquals("CANCELLED", cancelled.status());
        verify(workFeed).leaveChanged(leave);
        assertEquals(decidedAt, cancelled.decidedAt());
        verify(notifications).notifyUser(eq(manager.getId()), eq("Nhân viên hủy đơn nghỉ đã duyệt"), anyString(), eq("/approvals"));
    }

    @Test
    void anApprovedRequestThatHasStartedStays() {
        LeaveRequestEntity leave = pendingOf(employee);
        leave.setStatus(LeaveRequestEntity.APPROVED);
        leave.setStartDate(LocalDate.now(clock));
        when(currentUser.user()).thenReturn(employee);

        assertEquals("LEAVE_STARTED",
                assertThrows(ApiException.class, () -> service.cancel(leave.getId())).getCode());
    }

    @Test
    void theBalanceCountsPaidApprovedDaysOfThisYear() {
        when(currentUser.user()).thenReturn(employee);
        when(repository.sumDays(eq(employee.getId()), eq(Set.of("APPROVED")),
                eq(LocalDate.parse("2026-01-01")), eq(LocalDate.parse("2026-12-31")))).thenReturn(4.0);
        when(repository.sumDays(eq(employee.getId()), eq(Set.of("PENDING")), any(), any())).thenReturn(2.0);

        assertEquals(new LeaveDtos.LeaveBalance(12, 4, 2, 8), service.balance());
    }

    @Test
    void historyIsForTheOwnerAndTheDeciders() {
        LeaveRequestEntity leave = pendingOf(employee);
        when(currentUser.user()).thenReturn(otherManager);
        assertThrows(ApiException.class, () -> service.history(leave.getId()));
        when(currentUser.user()).thenReturn(manager);
        service.history(leave.getId());
        verify(approvals).history("LEAVE", leave.getId());
    }
}
