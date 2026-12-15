package com.tho.enterpriseai.timesheet;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.feed.HandledTicket;
import com.tho.enterpriseai.feed.HandledTicketRepository;
import com.tho.enterpriseai.task.WorkTask;
import com.tho.enterpriseai.task.WorkTaskRepository;
import com.tho.enterpriseai.team.TeamScope;
import com.tho.enterpriseai.timesheet.TimeDtos.Day;
import com.tho.enterpriseai.timesheet.TimeDtos.EntryRequest;
import com.tho.enterpriseai.timesheet.TimeDtos.EntryResponse;
import com.tho.enterpriseai.timesheet.TimeDtos.Options;
import com.tho.enterpriseai.timesheet.TimeDtos.ReviewRequest;
import com.tho.enterpriseai.timesheet.TimeDtos.Reviewer;
import com.tho.enterpriseai.timesheet.TimeDtos.Timesheet;
import com.tho.enterpriseai.timesheet.TimeDtos.WorkItem;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import jakarta.persistence.criteria.Path;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Limit;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Working time: a person logs the hours of each day, their manager confirms or
 * rejects them. Only confirmed hours count in the figures. A rejected entry can
 * be corrected and waits for the manager again; a confirmed one is final for the
 * employee, though the manager may still reject it after a mistake.
 */
@Service
public class TimeService {

    /** Normal and overtime hours together, Labour Code 2019, Article 107. */
    static final double MAX_HOURS_PER_DAY = 12;
    /** How long hours may be logged afterwards. */
    static final int DAYS_BACK = 31;
    private static final int MAX_RANGE_DAYS = 62;
    private static final int RECENT_TICKETS = 30;
    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("dd/MM/yyyy");

    private final TimeEntryRepository entries;
    private final WorkTaskRepository tasks;
    private final HandledTicketRepository tickets;
    private final WorkCalendar calendar;
    private final CurrentAccount currentAccount;
    private final TeamScope team;
    private final Clock clock;

    public TimeService(TimeEntryRepository entries, WorkTaskRepository tasks, HandledTicketRepository tickets,
                       WorkCalendar calendar, CurrentAccount currentAccount, TeamScope team, Clock clock) {
        this.entries = entries;
        this.tasks = tasks;
        this.tickets = tickets;
        this.calendar = calendar;
        this.currentAccount = currentAccount;
        this.team = team;
        this.clock = clock;
    }

    /** Own hours between two days, with which of those days had to be worked. */
    @Transactional(readOnly = true)
    public Timesheet mine(LocalDate from, LocalDate to) {
        User user = currentAccount.user();
        if (to.isBefore(from) || from.plusDays(MAX_RANGE_DAYS).isBefore(to)) {
            throw ApiException.badRequest("TIME_INVALID_RANGE", "Khoảng ngày không hợp lệ (tối đa hai tháng).");
        }
        List<Day> days = calendar.days(user.getId(), from, to);
        List<TimeEntry> found =
                entries.findByUserIdAndWorkDateBetweenOrderByWorkDateAscCreatedAtAsc(user.getId(), from, to);
        return new Timesheet(days,
                days.stream().filter(day -> WorkCalendar.WORKDAY.equals(day.kind())).count() * WorkCalendar.HOURS_PER_DAY,
                found.stream().filter(entry -> !TimeEntry.REJECTED.equals(entry.getStatus()))
                        .mapToDouble(TimeEntry::getHours).sum(),
                found.stream().filter(entry -> TimeEntry.CONFIRMED.equals(entry.getStatus()))
                        .mapToDouble(TimeEntry::getHours).sum(),
                found.stream().map(EntryResponse::of).toList());
    }

    @Transactional(readOnly = true)
    public Options options() {
        UUID me = currentAccount.user().getId();
        return new Options(
                tasks.findByAssigneeIdAndStatusInOrderByDueDateAsc(me,
                                List.of(WorkTask.TODO, WorkTask.IN_PROGRESS, WorkTask.SUBMITTED)).stream()
                        .map(task -> new WorkItem(task.getId(), task.getTitle())).toList(),
                tickets.findByAssigneeIdOrderByCreatedAtDesc(me, Limit.of(RECENT_TICKETS)).stream()
                        .map(ticket -> new WorkItem(ticket.getId(), ticket.getTicketCode() + " " + ticket.getTitle()))
                        .toList());
    }

    @Transactional
    public EntryResponse add(EntryRequest request) {
        User user = currentAccount.user();
        TimeEntry entry = TimeEntry.builder().user(user).createdAt(LocalDateTime.now(clock)).build();
        fill(entry, request, 0);
        return EntryResponse.of(entries.save(entry));
    }

    @Transactional
    public EntryResponse edit(UUID id, EntryRequest request) {
        TimeEntry entry = ownUnconfirmed(id);
        boolean sameDay = entry.getWorkDate().equals(request.workDate());
        fill(entry, request, sameDay && !TimeEntry.REJECTED.equals(entry.getStatus()) ? entry.getHours() : 0);
        return EntryResponse.of(entry);
    }

    @Transactional
    public void delete(UUID id) {
        entries.delete(ownUnconfirmed(id));
    }

    /** Checks the request and writes it into the entry, which then waits for the manager. */
    private void fill(TimeEntry entry, EntryRequest request, double alreadyCounted) {
        User user = entry.getUser();
        LocalDate day = request.workDate();
        LocalDate today = LocalDate.now(clock);
        if (day.isAfter(today)) {
            throw ApiException.badRequest("TIME_IN_FUTURE", "Chưa thể ghi giờ cho ngày sắp tới.");
        }
        if (day.isBefore(today.minusDays(DAYS_BACK))) {
            throw ApiException.badRequest("TIME_TOO_OLD",
                    "Chỉ ghi được giờ trong " + DAYS_BACK + " ngày gần nhất.");
        }
        if (Math.rint(request.hours() * 4) != request.hours() * 4) {
            throw ApiException.badRequest("TIME_STEP", "Số giờ tính theo bước 0,25 (15 phút).");
        }
        if (WorkCalendar.LEAVE.equals(calendar.days(user.getId(), day, day).get(0).kind())) {
            throw ApiException.badRequest("TIME_ON_LEAVE", "Ngày " + day.format(DAY) + " bạn đã được duyệt nghỉ phép.");
        }
        double thatDay = entries.hoursOn(user.getId(), day) - alreadyCounted;
        if (thatDay + request.hours() > MAX_HOURS_PER_DAY) {
            throw ApiException.badRequest("TIME_OVER_DAILY_LIMIT", String.format(Locale.GERMANY,
                    "Ngày %s đã ghi %.2f giờ; mỗi ngày tối đa 12 giờ, kể cả làm thêm.", day.format(DAY), thatDay));
        }
        WorkTask task = null;
        HandledTicket ticket = null;
        if (TimeEntry.TASK.equals(request.activity())) {
            task = request.workItemId() == null ? null : tasks.findById(request.workItemId()).orElse(null);
            if (task == null || !task.getAssignee().getId().equals(user.getId())
                    || WorkTask.CANCELLED.equals(task.getStatus())) {
                throw ApiException.badRequest("TIME_TASK_REQUIRED", "Vui lòng chọn một công việc đang giao cho bạn.");
            }
        } else if (TimeEntry.TICKET.equals(request.activity())) {
            ticket = request.workItemId() == null ? null : tickets.findById(request.workItemId()).orElse(null);
            if (ticket == null || !ticket.getAssigneeId().equals(user.getId())) {
                throw ApiException.badRequest("TIME_TICKET_REQUIRED", "Vui lòng chọn một yêu cầu IT do bạn xử lý.");
            }
        } else if (request.note() == null || request.note().isBlank()) {
            throw ApiException.badRequest("TIME_NOTE_REQUIRED", "Vui lòng ghi rõ nội dung công việc.");
        }
        entry.setWorkDate(day);
        entry.setHours(request.hours());
        entry.setActivity(request.activity());
        entry.setTask(task);
        entry.setTicket(ticket);
        entry.setNote(request.note() == null || request.note().isBlank() ? null : request.note().trim());
        entry.setStatus(TimeEntry.PENDING);
        entry.setReviewer(null);
        entry.setReviewNote(null);
        entry.setReviewedAt(null);
    }

    private TimeEntry ownUnconfirmed(UUID id) {
        TimeEntry entry = entries.findById(id).orElseThrow(() -> ApiException.notFound("Không tìm thấy dòng giờ làm."));
        if (!entry.getUser().getId().equals(currentAccount.user().getId())) {
            throw ApiException.forbidden("Bạn chỉ sửa được giờ làm của chính mình.");
        }
        if (TimeEntry.CONFIRMED.equals(entry.getStatus())) {
            throw ApiException.conflict("TIME_CONFIRMED", "Quản lý đã xác nhận dòng này nên không sửa được nữa.");
        }
        return entry;
    }

    /** Nobody confirms their own hours: the person's leader does (TeamScope), or else any administrator. */
    @Transactional(readOnly = true)
    public Reviewer reviewer() {
        User me = currentAccount.user();
        return team.leaderOf(me)
                .map(leader -> new Reviewer(leader.getId(), leader.getFullName(),
                        leader.getId().equals(me.getManagerId()) ? "DIRECT" : "DEPARTMENT"))
                .orElse(new Reviewer(null, null, "ADMIN"));
    }

    /** Hours of the people the viewer leads, the oldest day first. */
    @Transactional(readOnly = true)
    public PageResponse<EntryResponse> toReview(String status, UUID userId, int page, int size) {
        User viewer = currentAccount.user();
        return PageResponse.of(entries.findAll((entry, query, builder) -> {
            Path<User> person = entry.get("user");
            List<Predicate> wanted = new ArrayList<>();
            wanted.add(TeamScope.leads(viewer, person, builder));
            if (status != null) {
                wanted.add(builder.equal(entry.get("status"), status));
            }
            if (userId != null) {
                wanted.add(builder.equal(person.get("id"), userId));
            }
            return builder.and(wanted.toArray(Predicate[]::new));
        }, PageRequest.of(Math.max(0, page), Math.max(1, Math.min(size, 200)),
                Sort.by("workDate", "user.fullName", "createdAt"))), EntryResponse::of);
    }

    /** Confirms or rejects several entries together: all of them or, when one may not be decided on, none. */
    @Transactional
    public void review(ReviewRequest request) {
        User viewer = currentAccount.user();
        boolean rejected = TimeEntry.REJECTED.equals(request.decision());
        if (rejected && (request.note() == null || request.note().isBlank())) {
            throw ApiException.badRequest("TIME_REASON_REQUIRED", "Vui lòng nhập lý do từ chối.");
        }
        List<TimeEntry> chosen = entries.findAllById(request.ids());
        if (chosen.size() != request.ids().stream().distinct().count()) {
            throw ApiException.conflict("TIME_CHANGED", "Có dòng đã bị xóa, vui lòng tải lại.");
        }
        for (TimeEntry entry : chosen) {
            if (!TeamScope.leads(viewer, entry.getUser())) {
                throw ApiException.forbidden("Bạn chỉ xác nhận được giờ làm của nhân viên mình quản lý.");
            }
            entry.setStatus(request.decision());
            entry.setReviewer(viewer);
            entry.setReviewNote(request.note() == null || request.note().isBlank() ? null : request.note().trim());
            entry.setReviewedAt(LocalDateTime.now(clock));
        }
        if (rejected) {
            Map<User, List<TimeEntry>> byPerson = chosen.stream().collect(Collectors.groupingBy(TimeEntry::getUser));
            byPerson.forEach((person, rows) -> team.tell(person, "Giờ làm bị từ chối",
                    rows.size() + " dòng giờ làm cần sửa: " + request.note().trim(), "/work/time"));
        }
    }
}
