package com.tho.enterpriseai.leave;

import com.tho.enterpriseai.approval.ApprovalEntity;
import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.feed.WorkFeed;
import com.tho.enterpriseai.holiday.HolidayCalendar;
import com.tho.enterpriseai.leave.LeaveDtos.CreateLeaveRequest;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveBalance;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveResponse;
import com.tho.enterpriseai.leave.LeaveRequestRepository.StatusCount;
import com.tho.enterpriseai.notification.NotificationService;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import jakarta.persistence.criteria.Path;
import jakarta.persistence.criteria.Predicate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Leave requests: an employee asks (CN-07), the direct manager approves or
 * rejects (CN-08).
 *
 * PENDING -> APPROVED | REJECTED (manager) or CANCELLED (the employee). The
 * employee may also cancel an approved request until its first day; the days go
 * back to the allowance. Every decision is written to the approvals log.
 * Days are working days (Monday to Friday, no public holidays, HolidayCalendar);
 * a request counts in the year it starts in. Days beyond the yearly allowance are allowed once the employee
 * accepts them as unpaid; the manager still decides.
 */
@Service
public class LeaveService {

    private static final Set<String> HOLDING_DAYS = Set.of(LeaveRequestEntity.PENDING, LeaveRequestEntity.APPROVED);
    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("dd/MM/yyyy");

    private final LeaveRequestRepository repository;
    private final CurrentAccount currentAccount;
    private final NotificationService notifications;
    private final ApprovalLog approvals;
    private final HolidayCalendar calendar;
    private final WorkFeed workFeed;
    private final double daysPerYear;
    private final Clock clock;

    public LeaveService(
            LeaveRequestRepository repository,
            CurrentAccount currentAccount,
            NotificationService notifications,
            ApprovalLog approvals,
            HolidayCalendar calendar,
            WorkFeed workFeed,
            @Value("${app.leave-days-per-year:12}") double daysPerYear,
            Clock clock
    ) {
        this.repository = repository;
        this.currentAccount = currentAccount;
        this.notifications = notifications;
        this.approvals = approvals;
        this.calendar = calendar;
        this.workFeed = workFeed;
        this.daysPerYear = daysPerYear;
        this.clock = clock;
    }

    /**
     * Who may decide on this employee's requests: an administrator or the direct manager.
     * Never the employee.
     */
    static boolean canDecide(User decider, User employee) {
        if (decider.getId().equals(employee.getId())) {
            return false;
        }
        if ("ADMIN".equals(decider.getRole())) {
            return true;
        }
        if (!"MANAGER".equals(decider.getRole())) {
            return false;
        }
        // Without a manager only the administrators decide (approversOf), never a manager of another team.
        return employee.getManagerId() != null && employee.getManagerId().equals(decider.getId());
    }

    /**
     * Own requests; with mine=false a manager sees the requests they decide on
     * (an administrator: everyone's but their own), the same rule as canDecide.
     * userId narrows to one employee: the history shown next to a pending request.
     */
    @Transactional(readOnly = true)
    public PageResponse<LeaveResponse> list(boolean mine, List<String> statuses, UUID userId, UUID departmentId,
                                            Pageable pageable) {
        User viewer = currentAccount.user();
        boolean admin = "ADMIN".equals(viewer.getRole());
        boolean own = mine || (!admin && !"MANAGER".equals(viewer.getRole()));
        return PageResponse.of(repository.findAll((leave, query, builder) -> {
            Path<User> employee = leave.get("user");
            List<Predicate> wanted = new ArrayList<>();
            if (own) {
                wanted.add(builder.equal(employee.get("id"), viewer.getId()));
            } else {
                wanted.add(builder.notEqual(employee.get("id"), viewer.getId()));
                if (!admin) {
                    wanted.add(builder.equal(employee.get("managerId"), viewer.getId()));
                }
            }
            if (statuses != null && !statuses.isEmpty()) {
                wanted.add(leave.get("status").in(statuses));
            }
            if (userId != null) {
                wanted.add(builder.equal(employee.get("id"), userId));
            }
            if (departmentId != null) {
                wanted.add(builder.equal(employee.get("departmentId"), departmentId));
            }
            return builder.and(wanted.toArray(Predicate[]::new));
        }, pageable), LeaveResponse::from);
    }

    /** What waits for this person's decision and what was decided, for the approvals page. */
    public record Counts(long pending, double pendingDays, long approved, long rejected) {
    }

    @Transactional(readOnly = true)
    public Counts counts() {
        User viewer = currentAccount.user();
        boolean admin = "ADMIN".equals(viewer.getRole());
        if (!admin && !"MANAGER".equals(viewer.getRole())) {
            throw ApiException.forbidden("Chỉ Quản lý và Quản trị viên duyệt đơn nghỉ.");
        }
        Map<String, StatusCount> byStatus = repository.countDecidedBy(viewer.getId(), admin).stream()
                .collect(Collectors.toMap(StatusCount::status, Function.identity()));
        StatusCount none = new StatusCount("", 0, 0);
        StatusCount pending = byStatus.getOrDefault(LeaveRequestEntity.PENDING, none);
        return new Counts(pending.requests(), pending.days(),
                byStatus.getOrDefault(LeaveRequestEntity.APPROVED, none).requests(),
                byStatus.getOrDefault(LeaveRequestEntity.REJECTED, none).requests());
    }

    @Transactional(readOnly = true)
    public LeaveBalance balance() {
        return balanceOf(currentAccount.user().getId(), LocalDate.now(clock).getYear());
    }

    private LeaveBalance balanceOf(UUID userId, int year) {
        LocalDate from = LocalDate.of(year, 1, 1);
        LocalDate to = LocalDate.of(year, 12, 31);
        double used = repository.sumDays(userId, Set.of(LeaveRequestEntity.APPROVED), from, to);
        double pending = repository.sumDays(userId, Set.of(LeaveRequestEntity.PENDING), from, to);
        return new LeaveBalance(daysPerYear, used, pending, Math.max(0, daysPerYear - used));
    }

    @Transactional
    public LeaveResponse create(CreateLeaveRequest request) {
        User user = currentAccount.user();
        LocalDate start = request.startDate();
        LocalDate end = request.endDate();
        if (end.isBefore(start)) {
            throw ApiException.badRequest("LEAVE_INVALID_RANGE", "Ngày kết thúc phải sau hoặc bằng ngày bắt đầu.");
        }
        if (start.isBefore(LocalDate.now(clock))) {
            throw ApiException.badRequest("LEAVE_IN_PAST", "Không thể xin nghỉ cho ngày đã qua, vui lòng chọn lại.");
        }
        if (start.getYear() != end.getYear()) {
            throw ApiException.badRequest("LEAVE_ACROSS_YEARS",
                    "Đơn nghỉ không được kéo sang năm sau; vui lòng tách thành hai đơn.");
        }
        double days = calendar.workingDays(start, end);
        if (days == 0) {
            throw ApiException.badRequest("LEAVE_NO_WORKING_DAY",
                    "Khoảng ngày đã chọn chỉ gồm cuối tuần hoặc ngày lễ; không cần xin nghỉ.");
        }
        if (repository.overlaps(user.getId(), HOLDING_DAYS, start, end)) {
            throw ApiException.conflict("LEAVE_OVERLAP", String.format(
                    "Bạn đã có đơn nghỉ trùng khoảng %s – %s, vui lòng kiểm tra lại.", start.format(DAY), end.format(DAY)));
        }
        LeaveBalance balance = balanceOf(user.getId(), start.getYear());
        double available = Math.max(0, balance.total() - balance.used() - balance.pending());
        double unpaid = Math.max(0, days - available);
        if (unpaid > 0 && !Boolean.TRUE.equals(request.acceptUnpaid())) {
            // The client shows this warning and asks the employee to confirm.
            throw ApiException.badRequest("LEAVE_EXCEEDS_BALANCE", String.format(
                    "Đơn vượt %s ngày phép năm (còn có thể xin %s ngày, đã trừ đơn đang chờ duyệt) — "
                            + "phần vượt sẽ tính nghỉ không lương.", format(unpaid), format(available)));
        }

        LeaveRequestEntity leave = repository.save(LeaveRequestEntity.builder()
                .user(user)
                .startDate(start)
                .endDate(end)
                .totalDays(days)
                .unpaidDays(unpaid)
                .reason(request.reason().trim())
                .status(LeaveRequestEntity.PENDING)
                .createdAt(LocalDateTime.now(clock))
                .build());

        String body = String.format("%s gửi đơn nghỉ %s – %s (%s ngày làm việc%s).", user.getFullName(),
                start.format(DAY), end.format(DAY), format(days),
                unpaid > 0 ? ", trong đó " + format(unpaid) + " ngày không lương" : "");
        for (User approver : notifications.approversOf(user)) {
            notifications.notifyUser(approver.getId(), "Đơn nghỉ phép mới chờ duyệt", body, "/approvals");
        }
        return LeaveResponse.from(leave);
    }

    @Transactional
    public LeaveResponse approve(UUID id, String comment) {
        return decide(id, LeaveRequestEntity.APPROVED, comment);
    }

    @Transactional
    public LeaveResponse reject(UUID id, String comment) {
        if (comment == null || comment.isBlank()) {
            throw ApiException.badRequest("LEAVE_REASON_REQUIRED", "Vui lòng nhập lý do từ chối.");
        }
        return decide(id, LeaveRequestEntity.REJECTED, comment);
    }

    private LeaveResponse decide(UUID id, String decision, String comment) {
        User approver = currentAccount.user();
        LeaveRequestEntity leave = find(id);
        if (leave.getUser().getId().equals(approver.getId())) {
            throw ApiException.forbidden("Bạn không thể tự duyệt đơn nghỉ của mình.");
        }
        if (!canDecide(approver, leave.getUser())) {
            throw ApiException.forbidden("Chỉ quản lý trực tiếp của nhân viên mới được duyệt đơn này.");
        }
        requirePending(leave, "Đơn đã thay đổi trạng thái, vui lòng tải lại.");
        leave.setStatus(decision);
        leave.setApprover(approver);
        leave.setDecisionComment(comment == null || comment.isBlank() ? null : comment.trim());
        leave.setDecidedAt(LocalDateTime.now(clock));
        approvals.record(ApprovalEntity.LEAVE, leave.getId(), approver, decision, comment);

        boolean approved = LeaveRequestEntity.APPROVED.equals(decision);
        if (approved) {
            workFeed.leaveChanged(leave);
        }
        notifications.notifyUser(leave.getUser().getId(),
                approved ? "Đơn nghỉ phép đã được duyệt" : "Đơn nghỉ phép bị từ chối",
                String.format("Đơn nghỉ %s – %s %s bởi %s.%s", leave.getStartDate().format(DAY),
                        leave.getEndDate().format(DAY), approved ? "đã được duyệt" : "đã bị từ chối",
                        approver.getFullName(),
                        leave.getDecisionComment() == null ? "" : " Ghi chú: " + leave.getDecisionComment()),
                "/leave");
        return LeaveResponse.from(leave);
    }

    @Transactional
    public LeaveResponse cancel(UUID id) {
        User user = currentAccount.user();
        LeaveRequestEntity leave = find(id);
        if (!leave.getUser().getId().equals(user.getId())) {
            throw ApiException.forbidden("Bạn chỉ có thể hủy đơn của chính mình.");
        }
        boolean approved = LeaveRequestEntity.APPROVED.equals(leave.getStatus());
        if (!approved) {
            requirePending(leave, "Chỉ hủy được đơn đang chờ duyệt hoặc đã duyệt.");
        } else if (!leave.getStartDate().isAfter(LocalDate.now(clock))) {
            throw ApiException.conflict("LEAVE_STARTED",
                    "Kỳ nghỉ đã bắt đầu nên không hủy được; hãy liên hệ quản lý trực tiếp.");
        }
        leave.setStatus(LeaveRequestEntity.CANCELLED);
        // An approved request keeps who approved it and when; the cancellation is in the approvals log.
        if (!approved) {
            leave.setDecidedAt(LocalDateTime.now(clock));
        }
        approvals.record(ApprovalEntity.LEAVE, leave.getId(), user, LeaveRequestEntity.CANCELLED, null);
        if (approved) {
            workFeed.leaveChanged(leave);
            String body = String.format("%s đã hủy đơn nghỉ đã duyệt %s – %s.", user.getFullName(),
                    leave.getStartDate().format(DAY), leave.getEndDate().format(DAY));
            for (User approver : notifications.approversOf(user)) {
                notifications.notifyUser(approver.getId(), "Nhân viên hủy đơn nghỉ đã duyệt", body, "/approvals");
            }
        }
        return LeaveResponse.from(leave);
    }

    /** Decision history of one request, for its owner and the people who may decide on it. */
    @Transactional(readOnly = true)
    public List<ApprovalLog.Entry> history(UUID id) {
        User user = currentAccount.user();
        LeaveRequestEntity leave = find(id);
        if (!leave.getUser().getId().equals(user.getId()) && !canDecide(user, leave.getUser())) {
            throw ApiException.forbidden("Bạn không có quyền xem đơn này.");
        }
        return approvals.history(ApprovalEntity.LEAVE, id);
    }

    private LeaveRequestEntity find(UUID id) {
        return repository.findById(id).orElseThrow(() -> ApiException.notFound("Không tìm thấy đơn nghỉ phép."));
    }

    private static void requirePending(LeaveRequestEntity leave, String message) {
        if (!LeaveRequestEntity.PENDING.equals(leave.getStatus())) {
            throw ApiException.conflict("LEAVE_STATE_CHANGED", message);
        }
    }

    static String format(double days) {
        return days == Math.rint(days) ? String.valueOf((long) days) : String.valueOf(days);
    }
}
