package com.tho.enterpriseai;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.feed.ApprovedLeave;
import com.tho.enterpriseai.feed.HandledTicket;
import com.tho.enterpriseai.feed.PublicHoliday;
import com.tho.enterpriseai.figures.FigureService;
import com.tho.enterpriseai.figures.Figures;
import com.tho.enterpriseai.task.TaskDtos.TaskRequest;
import com.tho.enterpriseai.task.TaskDtos.TaskResponse;
import com.tho.enterpriseai.task.TaskDtos.UpdateResponse;
import com.tho.enterpriseai.task.TaskService;
import com.tho.enterpriseai.task.WorkTaskRepository;
import com.tho.enterpriseai.team.TeamService;
import com.tho.enterpriseai.team.TeamService.Member;
import com.tho.enterpriseai.timesheet.TimeDtos.EntryRequest;
import com.tho.enterpriseai.timesheet.TimeDtos.EntryResponse;
import com.tho.enterpriseai.timesheet.TimeDtos.ReviewRequest;
import com.tho.enterpriseai.timesheet.TimeDtos.Reviewer;
import com.tho.enterpriseai.timesheet.TimeDtos.Timesheet;
import com.tho.enterpriseai.timesheet.TimeService;
import com.tho.enterpriseai.user.User;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.junit.jupiter.api.function.Executable;
import org.springframework.beans.factory.annotation.Autowired;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Assigning work, logging hours and the figures added up from both. */
@EnabledIfEnvironmentVariable(named = "SERVICE_DB_TESTS", matches = "true")
class TasksAndTimeDatabaseTest extends WorkFixtures {

    private static final LocalDate MONTH_START = LocalDate.parse("2026-12-01");
    private static final LocalDate MONTH_END = LocalDate.parse("2026-12-31");

    @Autowired
    private TaskService tasks;
    @Autowired
    private TimeService time;
    @Autowired
    private FigureService figures;
    @Autowired
    private TeamService team;

    @BeforeEach
    void setUp() {
        people();
    }

    private static TaskRequest task(User assignee, String due, double hours) {
        return new TaskRequest(assignee.getId(), "Báo giá quý 1", null, "HIGH", MONTH_START, LocalDate.parse(due), hours);
    }

    private TaskResponse assigned(String due, double hours) {
        signIn(manager);
        return tasks.create(task(employee, due, hours));
    }

    private static EntryRequest hours(String day, double hours, String activity, UUID item) {
        return new EntryRequest(LocalDate.parse(day), hours, activity, item, "việc trong ngày");
    }

    private static void refused(String code, Executable call) {
        assertEquals(code, assertThrows(ApiException.class, call).getCode());
    }

    @Test
    void aTaskGoesFromAssignedToAcceptedAndKeepsItsHistory() {
        TaskResponse created = assigned("2026-12-20", 10);
        signIn(employee);
        assertEquals(1, tasks.list(true, null, null, false, null, 0, 10).totalElements());
        assertEquals("IN_PROGRESS", tasks.progress(created.id(), 40, "đã có số liệu").status());
        refused("TASK_RESULT_REQUIRED", () -> tasks.submit(created.id(), " "));
        tasks.submit(created.id(), "Đã gửi bảng giá");
        refused("TASK_STATE_CHANGED", () -> tasks.progress(created.id(), 50, null));

        signIn(manager);
        assertEquals(new WorkTaskRepository.Counts(0, 0, 1), tasks.counts());
        refused("TASK_REASON_REQUIRED", () -> tasks.sendBack(created.id(), null));
        assertNull(tasks.sendBack(created.id(), "thiếu chi phí vận chuyển").submittedAt());
        signIn(employee);
        tasks.submit(created.id(), "Đã bổ sung");
        signIn(manager);
        assertEquals("DONE", tasks.accept(created.id(), null).status());
        refused("TASK_STATE_CHANGED", () -> tasks.cancel(created.id(), null));

        db.flush();
        assertEquals(List.of("CREATED", "PROGRESS", "SUBMITTED", "RETURNED", "SUBMITTED", "ACCEPTED"),
                tasks.history(created.id()).stream().map(UpdateResponse::action).toList());
    }

    @Test
    void onlyThePersonsManagerDepartmentHeadOrAnAdminReachesTheirTasks() {
        TaskResponse created = assigned("2026-12-20", 10);
        refused("FORBIDDEN", () -> tasks.create(task(outsider, "2026-12-20", 5)));
        refused("FORBIDDEN", () -> tasks.create(task(manager, "2026-12-20", 5)));
        refused("TASK_INVALID_RANGE", () -> tasks.create(task(employee, "2026-11-20", 5)));

        signIn(head);
        assertTrue(tasks.list(false, null, null, false, "báo giá", 0, 10).content().get(0).canManage());
        signIn(admin);
        assertEquals(1, tasks.list(false, List.of("TODO"), employee.getId(), false, null, 0, 10).totalElements());
        signIn(outsider);
        assertEquals(0, tasks.list(false, null, null, false, null, 0, 10).totalElements());
        refused("FORBIDDEN", () -> tasks.history(created.id()));
        refused("FORBIDDEN", () -> tasks.progress(created.id(), 10, null));
    }

    @Test
    void hoursFollowTheDailyLimitTheLeaveAndTheOwnTasks() {
        TaskResponse created = assigned("2026-12-20", 10);
        db.persist(new ApprovedLeave(UUID.randomUUID(), employee.getId(), LocalDate.parse("2026-12-08"), LocalDate.parse("2026-12-08")));
        db.persist(new PublicHoliday(LocalDate.parse("2026-12-09"), "Ngày lễ thử"));
        signIn(employee);

        EntryResponse first = time.add(hours("2026-12-10", 8, "TASK", created.id()));
        refused("TIME_OVER_DAILY_LIMIT", () -> time.add(hours("2026-12-10", 4.25, "MEETING", null)));
        assertEquals(12, time.edit(first.id(), hours("2026-12-10", 12, "TASK", created.id())).hours());
        refused("TIME_IN_FUTURE", () -> time.add(hours("2026-12-12", 1, "MEETING", null)));
        refused("TIME_TOO_OLD", () -> time.add(hours("2026-11-01", 1, "MEETING", null)));
        refused("TIME_ON_LEAVE", () -> time.add(hours("2026-12-08", 1, "MEETING", null)));
        refused("TIME_STEP", () -> time.add(hours("2026-12-07", 1.1, "MEETING", null)));
        refused("TIME_TASK_REQUIRED", () -> time.add(hours("2026-12-07", 1, "TASK", UUID.randomUUID())));
        refused("TIME_TICKET_REQUIRED", () -> time.add(hours("2026-12-07", 1, "TICKET", null)));

        db.flush();
        Timesheet week = time.mine(LocalDate.parse("2026-12-07"), LocalDate.parse("2026-12-13"));
        assertEquals(List.of("WORKDAY", "LEAVE", "HOLIDAY", "WORKDAY", "WORKDAY", "WEEKEND", "WEEKEND"),
                week.days().stream().map(day -> day.kind()).toList());
        assertEquals(24, week.requiredHours());
        assertEquals(12, week.loggedHours());
        assertEquals(0, week.confirmedHours());
        assertEquals(12, tasks.list(true, null, null, false, null, 0, 10).content().get(0).loggedHours());
    }

    @Test
    void theManagerConfirmsOrRejectsAndAConfirmedEntryIsFinal() {
        signIn(employee);
        UUID good = time.add(hours("2026-12-10", 8, "MEETING", null)).id();
        UUID wrong = time.add(hours("2026-12-11", 8, "OTHER", null)).id();

        signIn(outsider);
        refused("FORBIDDEN", () -> time.review(new ReviewRequest(List.of(good), "CONFIRMED", null)));
        signIn(manager);
        assertEquals(2, time.toReview("PENDING", null, 0, 10).totalElements());
        time.review(new ReviewRequest(List.of(good), "CONFIRMED", null));
        refused("TIME_REASON_REQUIRED", () -> time.review(new ReviewRequest(List.of(wrong), "REJECTED", "")));
        time.review(new ReviewRequest(List.of(wrong), "REJECTED", "hôm đó nghỉ chiều"));

        signIn(employee);
        refused("TIME_CONFIRMED", () -> time.delete(good));
        assertEquals("PENDING", time.edit(wrong, hours("2026-12-11", 4, "OTHER", null)).status());
    }

    @Test
    void theTeamPageShowsOnlyThePeopleTheViewerLeadsWithWhatWaitsForThem() {
        TaskResponse created = assigned("2026-12-20", 10);
        signIn(employee);
        time.add(hours("2026-12-10", 8, "TASK", created.id()));
        UUID confirmed = time.add(hours("2026-12-09", 6, "MEETING", null)).id();
        signIn(manager);
        time.review(new ReviewRequest(List.of(confirmed), "CONFIRMED", null));
        db.flush();

        List<Member> mine = team.members(null, 0, 20).content();
        assertEquals(List.of("An", "Long"), mine.stream().map(Member::fullName).toList());
        Member an = mine.get(0);
        assertEquals("DIRECT", an.relation());
        assertEquals("Hà", an.managerName());
        assertEquals(1, an.openTasks());
        assertEquals(8, an.pendingHours());
        assertEquals(6, an.confirmedHours());
        assertEquals(List.of("An"), team.members("an", 0, 20).content().stream().map(Member::fullName).toList());

        signIn(head);
        List<Member> department = team.members(null, 0, 20).content();
        assertEquals(List.of("An", "Hà"), department.stream().map(Member::fullName).toList());
        assertEquals(List.of("DEPARTMENT", "DEPARTMENT"), department.stream().map(Member::relation).toList());
        signIn(admin);
        assertEquals(5, team.members(null, 0, 20).totalElements());
        signIn(outsider);
        assertEquals(0, team.members(null, 0, 20).totalElements());
    }

    @Test
    void aManagersHoursGoToTheirOwnLeaderAndNobodyConfirmsTheirOwn() {
        signIn(manager);
        assertEquals(new Reviewer(head.getId(), "Trưởng phòng", "DEPARTMENT"), time.reviewer());
        UUID own = time.add(hours("2026-12-10", 8, "MEETING", null)).id();
        assertEquals(0, time.toReview("PENDING", manager.getId(), 0, 10).totalElements());
        refused("FORBIDDEN", () -> time.review(new ReviewRequest(List.of(own), "CONFIRMED", null)));

        signIn(head);
        assertEquals(new Reviewer(null, null, "ADMIN"), time.reviewer());
        UUID headsOwn = time.add(hours("2026-12-10", 8, "MEETING", null)).id();
        time.review(new ReviewRequest(List.of(own), "CONFIRMED", null));
        refused("FORBIDDEN", () -> time.review(new ReviewRequest(List.of(headsOwn), "CONFIRMED", null)));
        signIn(admin);
        time.review(new ReviewRequest(List.of(headsOwn), "CONFIRMED", null));

        signIn(employee);
        assertEquals(new Reviewer(manager.getId(), "Hà", "DIRECT"), time.reviewer());
    }

    @Test
    void theFiguresFollowThePublishedFormulas() {
        // Working days 1 to 11 December 2026: 9, minus a holiday and a day of leave = 7 days, 56 hours.
        db.persist(new PublicHoliday(LocalDate.parse("2026-12-02"), "Ngày lễ thử"));
        db.persist(new ApprovedLeave(UUID.randomUUID(), employee.getId(), LocalDate.parse("2026-12-03"), LocalDate.parse("2026-12-03")));

        today("2026-12-04T09:00:00");
        UUID onTime = assigned("2026-12-10", 10).id();
        UUID late = assigned("2026-12-04", 5).id();
        UUID cancelled = assigned("2026-12-05", 5).id();
        assigned("2026-12-08", 5);                     // due and never handed in
        assigned("2026-12-30", 5);                     // not due yet
        tasks.cancel(cancelled, null);
        today("2026-12-07T09:00:00");
        signIn(employee);
        UUID worked = time.add(hours("2026-12-07", 8, "TASK", onTime)).id();
        UUID more = time.add(hours("2026-12-04", 4, "TASK", onTime)).id();
        time.add(hours("2026-12-04", 2, "MEETING", null));
        tasks.submit(onTime, "xong");
        tasks.submit(late, "xong, trễ ba ngày");
        signIn(manager);
        time.review(new ReviewRequest(List.of(worked, more), "CONFIRMED", null));
        tasks.accept(onTime, null);
        today("2026-12-11T09:00:00");

        signIn(employee);
        Figures mine = figures.mine(MONTH_START, MONTH_END).figures();
        assertEquals(56, mine.requiredHours());
        assertEquals(12, mine.confirmedHours());
        assertEquals(2, mine.pendingHours());
        assertEquals(0.214, mine.utilisation());
        assertEquals(3, mine.tasksDue());
        assertEquals(1, mine.tasksOnTime());
        assertEquals(0.333, mine.onTimeRate());
        assertEquals(1, mine.tasksDone());
        assertEquals(1.2, mine.estimateRatio());       // 12 confirmed hours on a task estimated at 10
        assertNull(mine.reopenRate());
        assertNull(mine.averageHandlingHours());
    }

    @Test
    void resolvedTicketsCountAsTheWorkOfTheItStaffWithoutEnteringThemAgain() {
        LocalDateTime taken = LocalDateTime.parse("2026-12-07T08:00:00");
        db.persist(new HandledTicket(UUID.randomUUID(), "IT-1", "VPN", "HIGH", "CLOSED", support.getId(), taken, taken, taken.plusHours(2), 0));
        db.persist(new HandledTicket(UUID.randomUUID(), "IT-2", "Máy in", "LOW", "RESOLVED", support.getId(), taken, taken, taken.plusHours(5), 1));
        db.persist(new HandledTicket(UUID.randomUUID(), "IT-3", "Email", "LOW", "IN_PROGRESS", support.getId(), taken, taken, null, 0));
        signIn(manager);
        var team = figures.team(MONTH_START, MONTH_END, null, null, 0, 10);
        assertEquals(List.of("An", "Long"), team.content().stream().map(FigureService.PersonFigures::fullName).toList());
        Figures work = team.content().get(1).figures();
        assertEquals(2, work.ticketsResolved());
        assertEquals(0.5, work.reopenRate());
        assertEquals(3.5, work.averageHandlingHours());

        signIn(head);                                  // heads the sales department: Hà and An, not Long
        assertEquals(2, figures.team(MONTH_START, MONTH_END, SALES, null, 0, 10).totalElements());
        signIn(support);
        assertEquals(1, time.options().tickets().stream().filter(item -> item.title().startsWith("IT-3")).count());
        assertFalse(time.add(hours("2026-12-07", 2, "TICKET", time.options().tickets().get(0).id())).id() == null);
    }
}
