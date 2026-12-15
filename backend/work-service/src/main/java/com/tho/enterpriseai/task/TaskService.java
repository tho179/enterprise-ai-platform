package com.tho.enterpriseai.task;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.task.TaskDtos.TaskRequest;
import com.tho.enterpriseai.task.TaskDtos.TaskResponse;
import com.tho.enterpriseai.task.TaskDtos.UpdateResponse;
import com.tho.enterpriseai.task.WorkTaskRepository.TaskHours;
import com.tho.enterpriseai.team.TeamScope;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import jakarta.persistence.criteria.Path;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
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
 * Work a manager assigns to the people they lead (TeamScope).
 *
 * TODO -> IN_PROGRESS (progress reported) -> SUBMITTED (result handed in) ->
 * DONE (accepted), or back to IN_PROGRESS when the manager returns it. The
 * manager may cancel a task until it is done. Every step is kept in the history.
 */
@Service
public class TaskService {

    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private static final String MY_TASKS = "/work/tasks";
    private static final String TEAM_TASKS = "/work/team";

    private final WorkTaskRepository tasks;
    private final TaskUpdateRepository updates;
    private final UserRepository users;
    private final CurrentAccount currentAccount;
    private final TeamScope team;
    private final Clock clock;

    public TaskService(WorkTaskRepository tasks, TaskUpdateRepository updates, UserRepository users,
                       CurrentAccount currentAccount, TeamScope team, Clock clock) {
        this.tasks = tasks;
        this.updates = updates;
        this.users = users;
        this.currentAccount = currentAccount;
        this.team = team;
        this.clock = clock;
    }

    /** Own tasks, or with mine=false those of the people the viewer leads; the nearest due date first. */
    @Transactional(readOnly = true)
    public PageResponse<TaskResponse> list(boolean mine, List<String> statuses, UUID assigneeId, boolean overdue,
                                           String q, int page, int size) {
        User viewer = currentAccount.user();
        LocalDate today = LocalDate.now(clock);
        String needle = q == null || q.isBlank() ? null : "%" + q.trim().toLowerCase(Locale.ROOT) + "%";
        Page<WorkTask> found = tasks.findAll((task, query, builder) -> {
            Path<User> assignee = task.get("assignee");
            List<Predicate> wanted = new ArrayList<>();
            wanted.add(mine ? builder.equal(assignee.get("id"), viewer.getId())
                    : TeamScope.leads(viewer, assignee, builder));
            if (statuses != null && !statuses.isEmpty()) {
                wanted.add(task.get("status").in(statuses));
            }
            if (assigneeId != null) {
                wanted.add(builder.equal(assignee.get("id"), assigneeId));
            }
            if (overdue) {
                wanted.add(task.get("status").in(WorkTask.TODO, WorkTask.IN_PROGRESS));
                wanted.add(builder.lessThan(task.get("dueDate"), today));
            }
            if (needle != null) {
                wanted.add(builder.or(builder.like(builder.lower(task.get("title")), needle),
                        builder.like(builder.lower(assignee.get("fullName")), needle)));
            }
            return builder.and(wanted.toArray(Predicate[]::new));
        }, PageRequest.of(Math.max(0, page), Math.max(1, Math.min(size, 100)), Sort.by("dueDate", "createdAt", "id")));
        Map<UUID, Double> hours = found.isEmpty() ? Map.of()
                : tasks.loggedHours(found.map(WorkTask::getId).getContent()).stream()
                .collect(Collectors.toMap(TaskHours::taskId, TaskHours::hours));
        return PageResponse.of(found,
                task -> TaskResponse.of(task, hours.getOrDefault(task.getId(), 0.0), viewer, today));
    }

    @Transactional(readOnly = true)
    public WorkTaskRepository.Counts counts() {
        User viewer = currentAccount.user();
        return tasks.counts(viewer.getId(), TeamScope.isAdmin(viewer), LocalDate.now(clock));
    }

    @Transactional(readOnly = true)
    public List<UpdateResponse> history(UUID id) {
        User viewer = currentAccount.user();
        WorkTask task = find(id);
        if (!task.getAssignee().getId().equals(viewer.getId()) && !TeamScope.leads(viewer, task.getAssignee())) {
            throw ApiException.forbidden("Bạn không có quyền xem công việc này.");
        }
        return updates.findByTaskIdOrderByCreatedAtAsc(id).stream().map(UpdateResponse::of).toList();
    }

    @Transactional
    public TaskResponse create(TaskRequest request) {
        User manager = currentAccount.user();
        User assignee = assignable(manager, request.assigneeId());
        checkDates(request);
        if (request.dueDate().isBefore(LocalDate.now(clock))) {
            throw ApiException.badRequest("TASK_DUE_IN_PAST", "Hạn hoàn thành đã qua, vui lòng chọn lại.");
        }
        WorkTask task = tasks.save(WorkTask.builder()
                .creator(manager).assignee(assignee)
                .title(request.title().trim()).description(blankToNull(request.description()))
                .priority(request.priority()).status(WorkTask.TODO)
                .startDate(request.startDate()).dueDate(request.dueDate()).estimatedHours(request.estimatedHours())
                .createdAt(LocalDateTime.now(clock)).build());
        log(task, manager, "CREATED", null);
        tellAssigned(task);
        return response(task, manager);
    }

    /** The manager corrects an open task or moves it to someone else; the employee is told. */
    @Transactional
    public TaskResponse edit(UUID id, TaskRequest request) {
        User manager = currentAccount.user();
        WorkTask task = managed(manager, id);
        if (!task.isOpen()) {
            throw ApiException.conflict("TASK_STATE_CHANGED", "Chỉ sửa được công việc chưa nộp kết quả.");
        }
        checkDates(request);
        List<String> changes = new ArrayList<>();
        if (!task.getAssignee().getId().equals(request.assigneeId())) {
            User assignee = assignable(manager, request.assigneeId());
            changes.add("Người nhận: " + task.getAssignee().getFullName() + " → " + assignee.getFullName());
            team.tell(task.getAssignee(), "Công việc đã chuyển cho người khác",
                    "\"" + task.getTitle() + "\" nay do " + assignee.getFullName() + " thực hiện.", MY_TASKS);
            task.setAssignee(assignee);
        }
        if (!task.getDueDate().equals(request.dueDate())) {
            changes.add("Hạn: " + task.getDueDate().format(DAY) + " → " + request.dueDate().format(DAY));
        }
        if (task.getEstimatedHours() != request.estimatedHours()) {
            changes.add("Giờ ước lượng: " + hours(task.getEstimatedHours()) + " → " + hours(request.estimatedHours()));
        }
        task.setTitle(request.title().trim());
        task.setDescription(blankToNull(request.description()));
        task.setPriority(request.priority());
        task.setStartDate(request.startDate());
        task.setDueDate(request.dueDate());
        task.setEstimatedHours(request.estimatedHours());
        log(task, manager, "EDITED", String.join("; ", changes));
        team.tell(task.getAssignee(), "Công việc được cập nhật", "\"" + task.getTitle() + "\""
                + (changes.isEmpty() ? " có nội dung mới." : ": " + String.join("; ", changes) + "."), MY_TASKS);
        return response(task, manager);
    }

    @Transactional
    public TaskResponse progress(UUID id, int progress, String note) {
        User user = currentAccount.user();
        WorkTask task = own(user, id);
        task.setProgress(progress);
        task.setStatus(WorkTask.IN_PROGRESS);
        log(task, user, "PROGRESS", note);
        return response(task, user);
    }

    @Transactional
    public TaskResponse submit(UUID id, String resultNote) {
        User user = currentAccount.user();
        WorkTask task = own(user, id);
        if (resultNote == null || resultNote.isBlank()) {
            throw ApiException.badRequest("TASK_RESULT_REQUIRED", "Vui lòng mô tả kết quả công việc.");
        }
        task.setProgress(100);
        task.setResultNote(resultNote.trim());
        task.setStatus(WorkTask.SUBMITTED);
        task.setSubmittedAt(LocalDateTime.now(clock));
        log(task, user, "SUBMITTED", resultNote);
        String body = user.getFullName() + " đã nộp kết quả \"" + task.getTitle() + "\".";
        if (TeamScope.leads(task.getCreator(), user) && task.getCreator().isActive()) {
            team.tell(task.getCreator(), "Công việc chờ nghiệm thu", body, TEAM_TASKS);
        } else {
            team.tellLeader(user, "Công việc chờ nghiệm thu", body, TEAM_TASKS);
        }
        return response(task, user);
    }

    @Transactional
    public TaskResponse accept(UUID id, String note) {
        User manager = currentAccount.user();
        WorkTask task = submitted(manager, id);
        task.setStatus(WorkTask.DONE);
        task.setCompletedAt(LocalDateTime.now(clock));
        log(task, manager, "ACCEPTED", note);
        team.tell(task.getAssignee(), "Công việc đã được nghiệm thu", "\"" + task.getTitle() + "\" đã hoàn thành."
                + (blankToNull(note) == null ? "" : " Nhận xét: " + note.trim()), MY_TASKS);
        return response(task, manager);
    }

    /** The result is not good enough yet: the task is open again and no longer counts as handed in. */
    @Transactional
    public TaskResponse sendBack(UUID id, String reason) {
        User manager = currentAccount.user();
        WorkTask task = submitted(manager, id);
        if (reason == null || reason.isBlank()) {
            throw ApiException.badRequest("TASK_REASON_REQUIRED", "Vui lòng nhập điều cần làm lại.");
        }
        task.setStatus(WorkTask.IN_PROGRESS);
        task.setSubmittedAt(null);
        log(task, manager, "RETURNED", reason);
        team.tell(task.getAssignee(), "Công việc cần làm lại",
                "\"" + task.getTitle() + "\": " + reason.trim(), MY_TASKS);
        return response(task, manager);
    }

    @Transactional
    public TaskResponse cancel(UUID id, String reason) {
        User manager = currentAccount.user();
        WorkTask task = managed(manager, id);
        if (WorkTask.DONE.equals(task.getStatus()) || WorkTask.CANCELLED.equals(task.getStatus())) {
            throw ApiException.conflict("TASK_STATE_CHANGED", "Công việc đã kết thúc, không hủy được nữa.");
        }
        task.setStatus(WorkTask.CANCELLED);
        log(task, manager, "CANCELLED", reason);
        team.tell(task.getAssignee(), "Công việc đã hủy", "\"" + task.getTitle() + "\" không cần làm nữa."
                + (blankToNull(reason) == null ? "" : " Lý do: " + reason.trim()), MY_TASKS);
        return response(task, manager);
    }

    private WorkTask find(UUID id) {
        return tasks.findById(id).orElseThrow(() -> ApiException.notFound("Không tìm thấy công việc."));
    }

    /** An open task of the person themselves. */
    private WorkTask own(User user, UUID id) {
        WorkTask task = find(id);
        if (!task.getAssignee().getId().equals(user.getId())) {
            throw ApiException.forbidden("Công việc này không giao cho bạn.");
        }
        if (!task.isOpen()) {
            throw ApiException.conflict("TASK_STATE_CHANGED", "Công việc đã nộp hoặc đã kết thúc, vui lòng tải lại.");
        }
        return task;
    }

    private WorkTask managed(User manager, UUID id) {
        WorkTask task = find(id);
        if (!TeamScope.leads(manager, task.getAssignee())) {
            throw ApiException.forbidden("Chỉ quản lý của người nhận việc mới thực hiện được thao tác này.");
        }
        return task;
    }

    private WorkTask submitted(User manager, UUID id) {
        WorkTask task = managed(manager, id);
        if (!WorkTask.SUBMITTED.equals(task.getStatus())) {
            throw ApiException.conflict("TASK_STATE_CHANGED", "Công việc không ở trạng thái chờ nghiệm thu, vui lòng tải lại.");
        }
        return task;
    }

    private User assignable(User manager, UUID assigneeId) {
        User assignee = users.findById(assigneeId)
                .orElseThrow(() -> ApiException.notFound("Không tìm thấy người nhận việc."));
        if (!TeamScope.leads(manager, assignee)) {
            throw ApiException.forbidden("Bạn chỉ giao việc được cho nhân viên mình quản lý.");
        }
        if (!assignee.isActive()) {
            throw ApiException.badRequest("ASSIGNEE_LOCKED", "Tài khoản người nhận việc đã bị khóa.");
        }
        return assignee;
    }

    private static void checkDates(TaskRequest request) {
        if (request.dueDate().isBefore(request.startDate())) {
            throw ApiException.badRequest("TASK_INVALID_RANGE", "Hạn hoàn thành phải sau hoặc bằng ngày bắt đầu.");
        }
    }

    private void tellAssigned(WorkTask task) {
        team.tell(task.getAssignee(), "Công việc mới", String.format("%s giao \"%s\", hạn %s, ước lượng %s giờ.",
                task.getCreator().getFullName(), task.getTitle(), task.getDueDate().format(DAY),
                hours(task.getEstimatedHours())), MY_TASKS);
    }

    private void log(WorkTask task, User actor, String action, String note) {
        updates.save(TaskUpdate.builder().task(task).actor(actor).action(action).progress(task.getProgress())
                .note(blankToNull(note)).createdAt(LocalDateTime.now(clock)).build());
    }

    private TaskResponse response(WorkTask task, User viewer) {
        double logged = tasks.loggedHours(List.of(task.getId())).stream().mapToDouble(TaskHours::hours).sum();
        return TaskResponse.of(task, logged, viewer, LocalDate.now(clock));
    }

    private static String hours(double value) {
        return value == Math.rint(value) ? String.valueOf((long) value) : String.valueOf(value).replace('.', ',');
    }

    private static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }
}
