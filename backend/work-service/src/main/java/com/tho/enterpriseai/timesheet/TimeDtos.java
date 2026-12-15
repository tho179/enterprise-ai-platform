package com.tho.enterpriseai.timesheet;

import com.tho.enterpriseai.team.PeopleController.Person;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

public final class TimeDtos {

    private TimeDtos() {
    }

    public record EntryRequest(
            @NotNull(message = "Vui lòng chọn ngày.") LocalDate workDate,
            @NotNull(message = "Vui lòng nhập số giờ.")
            @DecimalMin(value = "0.25", message = "Số giờ ít nhất là 0,25.")
            @DecimalMax(value = "12", message = "Mỗi ngày tối đa 12 giờ, kể cả làm thêm.") Double hours,
            @NotNull(message = "Vui lòng chọn loại công việc.")
            @Pattern(regexp = "TASK|TICKET|MEETING|TRAINING|OTHER", message = "Loại công việc không hợp lệ.") String activity,
            /** The task or ticket the hours were spent on; null for the other activities. */
            UUID workItemId,
            @Size(max = 500, message = "Ghi chú tối đa 500 ký tự.") String note
    ) {
    }

    public record ReviewRequest(
            @NotEmpty(message = "Vui lòng chọn ít nhất một dòng.")
            @Size(max = 200, message = "Mỗi lần duyệt tối đa 200 dòng.") List<UUID> ids,
            @NotNull(message = "Thiếu quyết định.")
            @Pattern(regexp = "CONFIRMED|REJECTED", message = "Quyết định không hợp lệ.") String decision,
            @Size(max = 500, message = "Ghi chú tối đa 500 ký tự.") String note
    ) {
    }

    public record EntryResponse(UUID id, Person user, LocalDate workDate, double hours, String activity, WorkItem workItem,
                                String note, String status, String reviewerName, String reviewNote,
                                LocalDateTime createdAt) {

        static EntryResponse of(TimeEntry entry) {
            WorkItem item = entry.getTask() != null ? new WorkItem(entry.getTask().getId(), entry.getTask().getTitle())
                    : entry.getTicket() != null ? new WorkItem(entry.getTicket().getId(),
                    entry.getTicket().getTicketCode() + " " + entry.getTicket().getTitle()) : null;
            return new EntryResponse(entry.getId(), Person.of(entry.getUser()), entry.getWorkDate(), entry.getHours(),
                    entry.getActivity(), item, entry.getNote(), entry.getStatus(),
                    entry.getReviewer() == null ? null : entry.getReviewer().getFullName(), entry.getReviewNote(),
                    entry.getCreatedAt());
        }
    }

    public record WorkItem(UUID id, String title) {
    }

    /** What hours can be logged on: the person's running tasks and the tickets they took. */
    public record Options(List<WorkItem> tasks, List<WorkItem> tickets) {
    }

    /** WORKDAY, WEEKEND, HOLIDAY or LEAVE; {@code holiday} is its name. */
    public record Day(LocalDate date, String kind, String holiday) {
    }

    public record Timesheet(List<Day> days, double requiredHours, double loggedHours, double confirmedHours,
                            List<EntryResponse> entries) {
    }

    /**
     * Who confirms the signed-in person's hours.
     *
     * @param relation DIRECT (their direct manager), DEPARTMENT (the head of their department)
     *                 or ADMIN (no such manager: any administrator, then fullName is null)
     */
    public record Reviewer(UUID id, String fullName, String relation) {
    }
}
