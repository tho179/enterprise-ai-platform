package com.tho.enterpriseai.task;

import com.tho.enterpriseai.team.PeopleController.Person;
import com.tho.enterpriseai.team.TeamScope;
import com.tho.enterpriseai.user.User;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.UUID;

public final class TaskDtos {

    private TaskDtos() {
    }

    /** A new task, or the new content of one that is still open. */
    public record TaskRequest(
            @NotNull(message = "Vui lòng chọn người nhận việc.") UUID assigneeId,
            @NotBlank(message = "Vui lòng nhập tên công việc.")
            @Size(max = 200, message = "Tên công việc tối đa 200 ký tự.") String title,
            @Size(max = 4000, message = "Mô tả tối đa 4000 ký tự.") String description,
            @NotNull(message = "Vui lòng chọn mức ưu tiên.")
            @Pattern(regexp = "LOW|MEDIUM|HIGH|URGENT", message = "Mức ưu tiên không hợp lệ.") String priority,
            @NotNull(message = "Vui lòng chọn ngày bắt đầu.") LocalDate startDate,
            @NotNull(message = "Vui lòng chọn hạn hoàn thành.") LocalDate dueDate,
            @NotNull(message = "Vui lòng nhập số giờ ước lượng.")
            @DecimalMin(value = "0.5", message = "Số giờ ước lượng ít nhất là 0,5.")
            @DecimalMax(value = "1000", message = "Số giờ ước lượng tối đa 1000; hãy chia nhỏ công việc.") Double estimatedHours
    ) {
    }

    public record ProgressRequest(
            @NotNull(message = "Vui lòng nhập tiến độ.")
            @Min(value = 0, message = "Tiến độ từ 0 đến 100%.")
            @Max(value = 100, message = "Tiến độ từ 0 đến 100%.") Integer progress,
            @Size(max = 2000, message = "Ghi chú tối đa 2000 ký tự.") String note
    ) {
    }

    public record NoteRequest(@Size(max = 2000, message = "Nội dung tối đa 2000 ký tự.") String note) {
    }

    public record TaskResponse(
            UUID id, String title, String description, Person creator, Person assignee, String priority, String status,
            LocalDate startDate, LocalDate dueDate, double estimatedHours, double loggedHours, int progress,
            String resultNote, LocalDateTime submittedAt, LocalDateTime completedAt, LocalDateTime createdAt,
            boolean overdue, boolean canManage
    ) {

        static TaskResponse of(WorkTask task, double loggedHours, User viewer, LocalDate today) {
            boolean late = task.getSubmittedAt() == null
                    ? task.isOpen() && task.getDueDate().isBefore(today)
                    : task.getSubmittedAt().toLocalDate().isAfter(task.getDueDate());
            return new TaskResponse(task.getId(), task.getTitle(), task.getDescription(), Person.of(task.getCreator()),
                    Person.of(task.getAssignee()), task.getPriority(), task.getStatus(), task.getStartDate(),
                    task.getDueDate(), task.getEstimatedHours(), loggedHours, task.getProgress(), task.getResultNote(),
                    task.getSubmittedAt(), task.getCompletedAt(), task.getCreatedAt(), late,
                    TeamScope.leads(viewer, task.getAssignee()));
        }
    }

    public record UpdateResponse(String action, String actorName, int progress, String note, LocalDateTime createdAt) {

        static UpdateResponse of(TaskUpdate update) {
            return new UpdateResponse(update.getAction(), update.getActor().getFullName(), update.getProgress(),
                    update.getNote(), update.getCreatedAt());
        }
    }
}
