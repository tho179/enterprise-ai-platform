package com.tho.enterpriseai.ticket;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Request and response bodies of /api/it-requests (field names match the web client). */
public final class TicketDtos {

    static final String CATEGORIES = "NETWORK|HARDWARE|SOFTWARE|ACCOUNT|OTHER|UNCLASSIFIED";
    static final String PRIORITIES = "LOW|MEDIUM|HIGH|URGENT";

    private TicketDtos() {
    }

    public record ClassifyRequest(
            @NotBlank(message = "Vui lòng nhập tiêu đề.") @Size(max = 300, message = "Tiêu đề tối đa 300 ký tự.") String title,
            @Size(max = 5000, message = "Mô tả tối đa 5000 ký tự.") String description
    ) {
    }

    public record CreateTicketRequest(
            @NotBlank(message = "Vui lòng nhập tiêu đề.") @Size(max = 300, message = "Tiêu đề tối đa 300 ký tự.") String title,
            @NotBlank(message = "Vui lòng mô tả sự cố.") @Size(max = 5000, message = "Mô tả tối đa 5000 ký tự.") String description,
            @NotNull(message = "Vui lòng chọn danh mục.") @Pattern(regexp = CATEGORIES, message = "Danh mục không hợp lệ.") String category,
            @NotNull(message = "Vui lòng chọn mức ưu tiên.") @Pattern(regexp = PRIORITIES, message = "Mức ưu tiên không hợp lệ.") String priority,
            @Size(max = 255, message = "Tên tệp đính kèm tối đa 255 ký tự.") String attachmentName,
            @DecimalMin("0") @DecimalMax("1") Double aiConfidence,
            // What the AI proposed before the employee changed anything (optional).
            @Pattern(regexp = CATEGORIES, message = "Danh mục AI không hợp lệ.") String aiCategory,
            @Pattern(regexp = PRIORITIES, message = "Mức ưu tiên AI không hợp lệ.") String aiPriority
    ) {
    }

    /** IT staff correct what the employee (or the AI) chose. */
    public record ReclassifyRequest(
            @NotNull(message = "Vui lòng chọn danh mục.") @Pattern(regexp = "NETWORK|HARDWARE|SOFTWARE|ACCOUNT|OTHER", message = "Danh mục không hợp lệ.") String category,
            @NotNull(message = "Vui lòng chọn mức ưu tiên.") @Pattern(regexp = PRIORITIES, message = "Mức ưu tiên không hợp lệ.") String priority,
            @Size(max = 1000, message = "Ghi chú tối đa 1000 ký tự.") String comment
    ) {
    }

    public record ResolveRequest(
            @NotBlank(message = "Vui lòng ghi chú cách đã xử lý.") @Size(max = 5000, message = "Ghi chú tối đa 5000 ký tự.") String resolutionNote
    ) {
    }

    public record Classification(String category, String priority, double confidence, String source) {
    }

    /** Steps for the IT staff; citations are the AI service's citation items, passed through as they are. */
    public record Suggestion(List<String> steps, List<Map<String, Object>> citations, String source) {
    }

    /** Ticket text as it would leave the company, masked, for the IT staff to check and edit. */
    public record HelpDraft(String text) {
    }

    public record HelpRequest(
            @NotBlank(message = "Nội dung gửi AI không được để trống.")
            @Size(max = 6000, message = "Nội dung tối đa 6000 ký tự.") String text,
            @Size(max = 2000, message = "Phần đã thử tối đa 2000 ký tự.") String tried
    ) {
    }

    /** risk: "safe", or "careful" for a step that may lose data or disturb other people. */
    public record HelpStep(String text, String risk) {
    }

    /** General knowledge of an outside LLM, not company rules: no citations, to be checked by the IT staff. */
    public record ExternalHelp(List<String> causes, List<HelpStep> steps, String model) {
    }

    public record TicketResponse(
            UUID id,
            String ticketCode,
            UUID requesterId,
            String requesterName,
            UUID assigneeId,
            String assigneeName,
            String title,
            String description,
            String attachmentName,
            Long attachmentSize,
            boolean hasAttachment,
            String category,
            String priority,
            Double aiConfidence,
            String aiCategory,
            String aiPriority,
            String status,
            String resolutionNote,
            LocalDateTime createdAt,
            LocalDateTime assignedAt,
            LocalDateTime resolvedAt,
            LocalDateTime closedAt
    ) {
        static TicketResponse from(TicketEntity ticket) {
            return new TicketResponse(
                    ticket.getId(),
                    ticket.getTicketCode(),
                    ticket.getRequester().getId(),
                    ticket.getRequester().getFullName(),
                    ticket.getAssignee() == null ? null : ticket.getAssignee().getId(),
                    ticket.getAssignee() == null ? null : ticket.getAssignee().getFullName(),
                    ticket.getTitle(),
                    ticket.getDescription(),
                    ticket.getAttachmentName(),
                    ticket.getAttachmentSize(),
                    ticket.getAttachmentPath() != null,
                    ticket.getCategory(),
                    ticket.getPriority(),
                    ticket.getAiConfidence(),
                    ticket.getAiCategory(),
                    ticket.getAiPriority(),
                    ticket.getStatus(),
                    ticket.getResolutionNote(),
                    ticket.getCreatedAt(),
                    ticket.getAssignedAt(),
                    ticket.getResolvedAt(),
                    ticket.getClosedAt());
        }
    }
}
