package com.tho.enterpriseai.leave;

import com.tho.enterpriseai.approval.ApprovalEntity;
import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.leave.LeaveDtos.CreateLeaveRequest;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveBalance;
import com.tho.enterpriseai.leave.LeaveDtos.LeaveResponse;
import com.tho.enterpriseai.notification.NotificationService;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.DayOfWeek;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Stream;

/**
 * Leave requests: an employee asks (CN-07), the direct manager approves or
 * rejects (CN-08).
 *
 * PENDING -> APPROVED | REJECTED (manager) or CANCELLED (the employee). A decided
 * request never changes again; every decision is written to the approvals log.
 * Days are working days (Monday to Friday); a request counts in the year it
 * starts in. Days beyond the yearly allowance are allowed once the employee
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
    private final double daysPerYear;
    private final Clock clock;

    public LeaveService(
            LeaveRequestRepository repository,
            CurrentAccount currentAccount,
            NotificationService notifications,
            ApprovalLog approvals,
            @Value("${app.leave-days-per-year:12}") double daysPerYear,
            Clock clock
    ) {
        this.repository = repository;
        this.currentAccount = currentAccount;
        this.notifications = notifications;
        this.approvals = approvals;
        this.daysPerYear = daysPerYear;
        this.clock = clock;
    }

    /** Monday to Friday between start and end, both included. */
    static double countWorkingDays(LocalDate start, LocalDate end) {
        return Stream.iterate(start, day -> !day.isAfter(end), day -> day.plusDays(1))
                .filter(day -> day.getDayOfWeek() != DayOfWeek.SATURDAY && day.getDayOfWeek() != DayOfWeek.SUNDAY)
                .count();
    }

    /**
     * Who may decide on this employee's requests: an admin; the direct manager;
     * any manager when the employee has none. Never the employee.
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
        return employee.getManagerId() == null || employee.getManagerId().equals(decider.getId());
    }

    /**
     * canDecide, plus the fallback when the direct manager was locked or lost the
     * MANAGER role: then every manager may decide, the same people
     * NotificationService.managersOf told about the request. Without it they are
     * notified, get 403 on approve, and the request waits forever.
     */
    boolean mayDecide(User decider, User employee) {
        if (canDecide(decider, employee)) {
            return true;
        }
        return "MANAGER".equals(decider.getRole())
                && !decider.getId().equals(employee.getId())
                && notifications.managersOf(employee).stream().anyMatch(m -> m.getId().equals(decider.getId()));
    }

    /**
     * Own requests; with mine=false a manager sees the requests they decide on
     * (an admin: all). userId narrows to one employee: the request history
     * shown next to a pending request.
     */
    @Transactional(readOnly = true)
    public List<LeaveResponse> list(boolean mine, String status, UUID userId) {
        User user = currentAccount.user();
        boolean decider = "MANAGER".equals(user.getRole()) || "ADMIN".equals(user.getRole());
        Stream<LeaveRequestEntity> rows;
        if (mine || !decider) {
            rows = repository.findByUserIdOrderByCreatedAtDesc(user.getId()).stream();
        } else {
            Map<UUID, Boolean> decides = new HashMap<>();
            rows = repository.findAllByOrderByCreatedAtDesc().stream()
                    .filter(leave -> decides.computeIfAbsent(leave.getUser().getId(),
                            employeeId -> mayDecide(user, leave.getUser())));
        }
        return rows
                .filter(leave -> status == null || status.equals(leave.getStatus()))
                .filter(leave -> userId == null || userId.equals(leave.getUser().getId()))
                .map(LeaveResponse::from)
                .toList();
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
        double days = countWorkingDays(start, end);
        if (days == 0) {
            throw ApiException.badRequest("LEAVE_NO_WORKING_DAY",
                    "Khoảng ngày đã chọn chỉ gồm thứ Bảy, Chủ nhật; không cần xin nghỉ.");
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
        for (User manager : notifications.managersOf(user)) {
            notifications.notifyUser(manager.getId(), "Đơn nghỉ phép mới chờ duyệt", body, "/approvals");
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
        if (!mayDecide(approver, leave.getUser())) {
            throw ApiException.forbidden("Chỉ quản lý trực tiếp của nhân viên mới được duyệt đơn này.");
        }
        requirePending(leave, "Đơn đã thay đổi trạng thái, vui lòng tải lại.");
        leave.setStatus(decision);
        leave.setApprover(approver);
        leave.setDecisionComment(comment == null || comment.isBlank() ? null : comment.trim());
        leave.setDecidedAt(LocalDateTime.now(clock));
        approvals.record(ApprovalEntity.LEAVE, leave.getId(), approver, decision, comment);

        boolean approved = LeaveRequestEntity.APPROVED.equals(decision);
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
        requirePending(leave, "Chỉ có thể hủy đơn đang chờ duyệt.");
        leave.setStatus(LeaveRequestEntity.CANCELLED);
        leave.setDecidedAt(LocalDateTime.now(clock));
        approvals.record(ApprovalEntity.LEAVE, leave.getId(), user, LeaveRequestEntity.CANCELLED, null);
        return LeaveResponse.from(leave);
    }

    /** Decision history of one request, for its owner and the people who may decide on it. */
    @Transactional(readOnly = true)
    public List<ApprovalLog.Entry> history(UUID id) {
        User user = currentAccount.user();
        LeaveRequestEntity leave = find(id);
        if (!leave.getUser().getId().equals(user.getId()) && !mayDecide(user, leave.getUser())) {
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
