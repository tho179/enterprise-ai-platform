package com.tho.enterpriseai.ticket;

import com.tho.enterpriseai.ai.AiGatewayClient;
import com.tho.enterpriseai.approval.ApprovalEntity;
import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.notification.NotificationService;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.ticket.TicketDtos.Classification;
import com.tho.enterpriseai.ticket.TicketDtos.CreateTicketRequest;
import com.tho.enterpriseai.ticket.TicketDtos.Suggestion;
import com.tho.enterpriseai.ticket.TicketDtos.TicketResponse;
import com.tho.enterpriseai.user.User;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClientException;
import org.springframework.web.multipart.MultipartFile;

import java.time.Clock;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * IT tickets: an employee reports a problem with an AI-proposed category and
 * priority (CN-09); the IT staff take it, get AI handling steps from the
 * knowledge base, resolve and close it (CN-10).
 *
 * OPEN -> IN_PROGRESS (taken) -> RESOLVED -> CLOSED; the requester may reopen
 * a RESOLVED or CLOSED ticket (REOPENED), which goes back to the queue.
 */
@Service
public class TicketService {

    private static final Logger logger = LoggerFactory.getLogger(TicketService.class);
    static final Set<String> HANDLERS = Set.of("IT_SUPPORT", "ADMIN");

    private final TicketRepository repository;
    private final CurrentAccount currentAccount;
    private final NotificationService notifications;
    private final AiGatewayClient ai;
    private final ApprovalLog approvals;
    private final TicketAttachmentStore attachments;
    private final Clock clock;

    public TicketService(
            TicketRepository repository,
            CurrentAccount currentAccount,
            NotificationService notifications,
            AiGatewayClient ai,
            ApprovalLog approvals,
            TicketAttachmentStore attachments,
            Clock clock
    ) {
        this.repository = repository;
        this.currentAccount = currentAccount;
        this.notifications = notifications;
        this.ai = ai;
        this.approvals = approvals;
        this.attachments = attachments;
        this.clock = clock;
    }

    /** The file and how to serve it. */
    public record Attachment(Path file, String name, String type) {
    }

    /** IT staff and admins see the whole queue unless mine=true; everyone else sees their own tickets. */
    @Transactional(readOnly = true)
    public List<TicketResponse> list(boolean mine, String status, String priority, String q) {
        User user = currentAccount.user();
        boolean everyone = !mine && HANDLERS.contains(user.getRole());
        List<TicketEntity> rows = everyone
                ? repository.findAllByOrderByCreatedAtDesc()
                : repository.findByRequesterIdOrderByCreatedAtDesc(user.getId());
        String needle = q == null ? "" : q.trim().toLowerCase(Locale.ROOT);
        return rows.stream()
                .filter(ticket -> status == null || status.equals(ticket.getStatus()))
                .filter(ticket -> priority == null || priority.equals(ticket.getPriority()))
                .filter(ticket -> needle.isEmpty()
                        || ticket.getTitle().toLowerCase(Locale.ROOT).contains(needle)
                        || ticket.getTicketCode().toLowerCase(Locale.ROOT).contains(needle))
                .map(TicketResponse::from)
                .toList();
    }

    /** The AI's proposal shown before sending; without the AI service the employee picks by hand. */
    public Classification classify(String title, String description) {
        try {
            Map<String, Object> result = ai.post("/api/v1/tickets/classify",
                    Map.of("title", title, "description", description == null ? "" : description));
            return new Classification(
                    String.valueOf(result.get("category")),
                    String.valueOf(result.get("priority")),
                    ((Number) result.getOrDefault("confidence", 0)).doubleValue(),
                    String.valueOf(result.getOrDefault("source", "rules")));
        } catch (RestClientException | NullPointerException | ClassCastException exception) {
            logger.warn("Ticket classification unavailable: {}", exception.getMessage());
            return new Classification("UNCLASSIFIED", "MEDIUM", 0, "none");
        }
    }

    @Transactional
    public TicketResponse create(CreateTicketRequest request) {
        User requester = currentAccount.user();
        LocalDateTime now = LocalDateTime.now(clock);
        String category = "UNCLASSIFIED".equals(request.category()) ? "OTHER" : request.category();
        TicketEntity ticket = repository.save(TicketEntity.builder()
                .ticketCode(String.format("IT-%d-%04d", now.getYear(), repository.nextNumber()))
                .requester(requester)
                .title(request.title().trim())
                .description(request.description().trim())
                .attachmentName(blankToNull(request.attachmentName()))
                .category(category)
                .priority(request.priority())
                .aiCategory(request.aiCategory())
                .aiPriority(request.aiPriority())
                .aiConfidence(request.aiConfidence())
                .status(TicketEntity.OPEN)
                .createdAt(now)
                .build());
        notifications.notifyRole("IT_SUPPORT", requester.getId(),
                "Ticket mới " + ticket.getTicketCode(),
                String.format("[%s] %s – %s", ticket.getPriority(), ticket.getTitle(), requester.getFullName()),
                "/tickets/queue");
        return TicketResponse.from(ticket);
    }

    @Transactional
    public TicketResponse assign(UUID id) {
        User handler = requireHandler();
        TicketEntity ticket = find(id);
        if (TicketEntity.CLOSED.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_CLOSED", "Ticket đã đóng.");
        }
        if (TicketEntity.IN_PROGRESS.equals(ticket.getStatus()) && ticket.getAssignee() != null
                && !ticket.getAssignee().getId().equals(handler.getId())) {
            throw ApiException.conflict("TICKET_TAKEN",
                    "Ticket đã được tiếp nhận bởi " + ticket.getAssignee().getFullName() + ".");
        }
        if (!TicketEntity.OPEN.equals(ticket.getStatus()) && !TicketEntity.REOPENED.equals(ticket.getStatus())
                && !TicketEntity.IN_PROGRESS.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_STATE_CHANGED", "Ticket đã thay đổi trạng thái, vui lòng tải lại.");
        }
        ticket.setAssignee(handler);
        ticket.setStatus(TicketEntity.IN_PROGRESS);
        ticket.setAssignedAt(LocalDateTime.now(clock));
        approvals.record(ApprovalEntity.IT, ticket.getId(), handler, "ASSIGNED", null);
        notifications.notifyUser(ticket.getRequester().getId(),
                "Ticket " + ticket.getTicketCode() + " đã được tiếp nhận",
                handler.getFullName() + " đang xử lý yêu cầu \"" + ticket.getTitle() + "\".",
                "/tickets");
        return TicketResponse.from(ticket);
    }

    /** Handling steps from the knowledge base, filtered by the handler's role like any chat question. */
    @Transactional(readOnly = true)
    public Suggestion suggestions(UUID id) {
        User handler = requireHandler();
        TicketEntity ticket = find(id);
        Map<String, Object> body = new HashMap<>();
        body.put("title", ticket.getTitle());
        body.put("description", ticket.getDescription());
        body.put("category", ticket.getCategory());
        if (!"ADMIN".equals(handler.getRole())) {
            body.put("user_roles", List.of(handler.getRole()));
        }
        try {
            Map<String, Object> result = ai.post("/api/v1/tickets/suggest", body);
            return toSuggestion(result);
        } catch (RestClientException exception) {
            logger.error("Ticket suggestions failed", exception);
            throw new ApiException(HttpStatus.BAD_GATEWAY, "AI_UNAVAILABLE",
                    "Dịch vụ AI đang gặp sự cố, vui lòng thử lại sau.");
        }
    }

    @SuppressWarnings("unchecked")
    static Suggestion toSuggestion(Map<String, Object> result) {
        Object steps = result == null ? null : result.get("steps");
        Object citations = result == null ? null : result.get("citations");
        return new Suggestion(
                steps instanceof List<?> list ? list.stream().map(String::valueOf).toList() : List.of(),
                citations instanceof List<?> list ? (List<Map<String, Object>>) list : List.of(),
                result == null ? "none" : String.valueOf(result.getOrDefault("source", "kb")));
    }

    @Transactional
    public TicketResponse resolve(UUID id, String note) {
        User handler = requireHandler();
        TicketEntity ticket = find(id);
        if (!TicketEntity.IN_PROGRESS.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_STATE_CHANGED", "Chỉ xử lý xong được ticket đang được xử lý.");
        }
        if (ticket.getAssignee() != null && !ticket.getAssignee().getId().equals(handler.getId())
                && !"ADMIN".equals(handler.getRole())) {
            throw ApiException.forbidden("Ticket đang do " + ticket.getAssignee().getFullName() + " xử lý.");
        }
        ticket.setStatus(TicketEntity.RESOLVED);
        ticket.setResolutionNote(note.trim());
        ticket.setResolvedAt(LocalDateTime.now(clock));
        approvals.record(ApprovalEntity.IT, ticket.getId(), handler, TicketEntity.RESOLVED, note);
        notifications.notifyUser(ticket.getRequester().getId(),
                "Ticket " + ticket.getTicketCode() + " đã được xử lý",
                "Cách xử lý: " + note.trim() + " Nếu sự cố vẫn còn, bạn có thể mở lại ticket.",
                "/tickets");
        return TicketResponse.from(ticket);
    }

    /** The requester confirms the fix, or the IT staff close a resolved ticket. */
    @Transactional
    public TicketResponse close(UUID id) {
        User user = currentAccount.user();
        TicketEntity ticket = find(id);
        boolean owner = ticket.getRequester().getId().equals(user.getId());
        if (!owner && !HANDLERS.contains(user.getRole())) {
            throw ApiException.forbidden("Bạn không có quyền đóng ticket này.");
        }
        if (!TicketEntity.RESOLVED.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_STATE_CHANGED", "Chỉ đóng được ticket đã xử lý xong.");
        }
        ticket.setStatus(TicketEntity.CLOSED);
        ticket.setClosedAt(LocalDateTime.now(clock));
        approvals.record(ApprovalEntity.IT, ticket.getId(), user, TicketEntity.CLOSED, null);
        return TicketResponse.from(ticket);
    }

    @Transactional
    public TicketResponse reopen(UUID id) {
        User user = currentAccount.user();
        TicketEntity ticket = find(id);
        if (!ticket.getRequester().getId().equals(user.getId())) {
            throw ApiException.forbidden("Chỉ người gửi mới mở lại được ticket.");
        }
        if (!TicketEntity.RESOLVED.equals(ticket.getStatus()) && !TicketEntity.CLOSED.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_STATE_CHANGED", "Chỉ mở lại được ticket đã xử lý hoặc đã đóng.");
        }
        ticket.setStatus(TicketEntity.REOPENED);
        ticket.setResolvedAt(null);
        ticket.setClosedAt(null);
        approvals.record(ApprovalEntity.IT, ticket.getId(), user, TicketEntity.REOPENED, null);
        String title = "Ticket " + ticket.getTicketCode() + " được mở lại";
        String body = user.getFullName() + " báo sự cố \"" + ticket.getTitle() + "\" vẫn còn.";
        if (ticket.getAssignee() != null) {
            notifications.notifyUser(ticket.getAssignee().getId(), title, body, "/tickets/queue");
        } else {
            notifications.notifyRole("IT_SUPPORT", user.getId(), title, body, "/tickets/queue");
        }
        return TicketResponse.from(ticket);
    }

    /** IT staff correct the category or priority; the change and its reason are logged. */
    @Transactional
    public TicketResponse reclassify(UUID id, String category, String priority, String comment) {
        User handler = requireHandler();
        TicketEntity ticket = find(id);
        if (TicketEntity.CLOSED.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_CLOSED", "Ticket đã đóng.");
        }
        if (category.equals(ticket.getCategory()) && priority.equals(ticket.getPriority())) {
            return TicketResponse.from(ticket);
        }
        String change = String.format("%s/%s → %s/%s", ticket.getCategory(), ticket.getPriority(), category, priority);
        ticket.setCategory(category);
        ticket.setPriority(priority);
        approvals.record(ApprovalEntity.IT, ticket.getId(), handler, "RECLASSIFIED",
                comment == null || comment.isBlank() ? change : change + ". " + comment.trim());
        return TicketResponse.from(ticket);
    }

    /** The requester attaches one file (a new one replaces the previous). */
    @Transactional
    public TicketResponse attach(UUID id, MultipartFile file) {
        User user = currentAccount.user();
        TicketEntity ticket = find(id);
        if (!ticket.getRequester().getId().equals(user.getId())) {
            throw ApiException.forbidden("Chỉ người gửi mới đính kèm được tệp cho ticket.");
        }
        if (TicketEntity.CLOSED.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_CLOSED", "Ticket đã đóng.");
        }
        TicketAttachmentStore.Stored stored = attachments.save(ticket.getId(), file);
        String previous = ticket.getAttachmentPath();
        ticket.setAttachmentName(stored.originalName());
        ticket.setAttachmentPath(stored.path());
        ticket.setAttachmentSize(stored.size());
        ticket.setAttachmentType(stored.type());
        attachments.deleteQuietly(previous);
        return TicketResponse.from(ticket);
    }

    @Transactional(readOnly = true)
    public Attachment attachment(UUID id) {
        TicketEntity ticket = readable(id);
        if (ticket.getAttachmentPath() == null) {
            throw ApiException.notFound("Ticket không có tệp đính kèm.");
        }
        return new Attachment(attachments.open(ticket.getAttachmentPath()), ticket.getAttachmentName(),
                ticket.getAttachmentType());
    }

    @Transactional(readOnly = true)
    public List<ApprovalLog.Entry> history(UUID id) {
        readable(id);
        return approvals.history(ApprovalEntity.IT, id);
    }

    /** The requester and the IT staff may read a ticket's file and history. */
    private TicketEntity readable(UUID id) {
        User user = currentAccount.user();
        TicketEntity ticket = find(id);
        if (!ticket.getRequester().getId().equals(user.getId()) && !HANDLERS.contains(user.getRole())) {
            throw ApiException.forbidden("Bạn không có quyền xem ticket này.");
        }
        return ticket;
    }

    private User requireHandler() {
        User user = currentAccount.user();
        if (!HANDLERS.contains(user.getRole())) {
            throw ApiException.forbidden("Chỉ bộ phận IT mới xử lý được ticket.");
        }
        return user;
    }

    private TicketEntity find(UUID id) {
        return repository.findById(id).orElseThrow(() -> ApiException.notFound("Không tìm thấy ticket."));
    }

    private static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }
}
