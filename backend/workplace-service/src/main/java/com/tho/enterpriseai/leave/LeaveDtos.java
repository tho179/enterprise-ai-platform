package com.tho.enterpriseai.leave;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.UUID;

/** Request and response bodies of /api/leave-requests (field names match the web client). */
public final class LeaveDtos {

    private LeaveDtos() {
    }

    public record CreateLeaveRequest(
            @NotNull(message = "Vui lòng chọn ngày bắt đầu.") LocalDate startDate,
            @NotNull(message = "Vui lòng chọn ngày kết thúc.") LocalDate endDate,
            // Ignored: the server counts the working days itself (LeaveService.countWorkingDays).
            Double totalDays,
            @NotBlank(message = "Vui lòng nhập lý do nghỉ.") @Size(max = 1000, message = "Lý do tối đa 1000 ký tự.") String reason,
            // True once the employee has confirmed that days beyond the allowance are unpaid.
            Boolean acceptUnpaid
    ) {
    }

    public record DecisionRequest(@Size(max = 1000, message = "Nhận xét tối đa 1000 ký tự.") String comment) {
    }

    public record LeaveResponse(
            UUID id,
            UUID userId,
            String employeeName,
            LocalDate startDate,
            LocalDate endDate,
            double totalDays,
            double unpaidDays,
            String reason,
            String status,
            LocalDateTime createdAt,
            String approverName,
            String comment,
            LocalDateTime decidedAt
    ) {
        static LeaveResponse from(LeaveRequestEntity leave) {
            return new LeaveResponse(
                    leave.getId(),
                    leave.getUser().getId(),
                    leave.getUser().getFullName(),
                    leave.getStartDate(),
                    leave.getEndDate(),
                    leave.getTotalDays(),
                    leave.getUnpaidDays(),
                    leave.getReason(),
                    leave.getStatus(),
                    leave.getCreatedAt(),
                    leave.getApprover() == null ? null : leave.getApprover().getFullName(),
                    leave.getDecisionComment(),
                    leave.getDecidedAt());
        }
    }

    /** Days of the current calendar year: entitlement, approved, waiting for a decision, not yet used. */
    public record LeaveBalance(double total, double used, double pending, double remaining) {
    }
}
