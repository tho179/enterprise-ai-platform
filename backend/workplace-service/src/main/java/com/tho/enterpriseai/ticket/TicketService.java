package com.tho.enterpriseai.ticket;

import com.tho.enterpriseai.ai.AiGatewayClient;
import com.tho.enterpriseai.approval.ApprovalEntity;
import com.tho.enterpriseai.approval.ApprovalLog;
import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.config.PageResponse;
import com.tho.enterpriseai.feed.WorkFeed;
import com.tho.enterpriseai.notification.NotificationService;
import com.tho.enterpriseai.security.Roles;
import com.tho.enterpriseai.ticket.TicketDtos.Classification;
import com.tho.enterpriseai.ticket.TicketDtos.CreateTicketRequest;
import com.tho.enterpriseai.ticket.TicketDtos.ExternalHelp;
import com.tho.enterpriseai.ticket.TicketDtos.HelpDraft;
import com.tho.enterpriseai.ticket.TicketDtos.HelpStep;
import com.tho.enterpriseai.ticket.TicketDtos.Suggestion;
import com.tho.enterpriseai.ticket.TicketDtos.TicketResponse;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClientException;
import org.springframework.web.multipart.MultipartFile;

import java.time.Clock;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * IT tickets: an employee reports a problem with an AI-proposed category and
 * priority (CN-09); the IT staff take it, get AI handling steps from the
 * knowledge base, or from an outside AI when the base has no document, resolve
 * and close it (CN-10).
 *
 * OPEN -> IN_PROGRESS (taken) -> RESOLVED -> CLOSED; the requester may reopen
 * a RESOLVED or CLOSED ticket (REOPENED), which goes back to the queue.
 */
@Service
public class TicketService {

    private static final Logger logger = LoggerFactory.getLogger(TicketService.class);
    static final Set<String> HANDLERS = Set.of("IT_SUPPORT", "ADMIN");

    private static final int MAX_PAGE = 200;

    private final TicketRepository repository;
    private final CurrentAccount currentAccount;
    private final NotificationService notifications;
    private final AiGatewayClient ai;
    private final ApprovalLog approvals;
    private final TicketAttachmentStore attachments;
    private final WorkFeed workFeed;
    private final Clock clock;

    public TicketService(
            TicketRepository repository,
            CurrentAccount currentAccount,
            NotificationService notifications,
            AiGatewayClient ai,
            ApprovalLog approvals,
            TicketAttachmentStore attachments,
            WorkFeed workFeed,
            Clock clock
    ) {
        this.repository = repository;
        this.currentAccount = currentAccount;
        this.notifications = notifications;
        this.ai = ai;
        this.approvals = approvals;
        this.attachments = attachments;
        this.workFeed = workFeed;
        this.clock = clock;
    }

    /** The file and how to serve it. */
    public record Attachment(Path file, String name, String type) {
    }

    /**
     * IT staff and admins see the whole queue unless mine=true, unfinished tickets
     * first and the most urgent on top; everyone else sees their own, newest first.
     */
    @Transactional(readOnly = true)
    public PageResponse<TicketResponse> list(boolean mine, List<String> statuses, String priority, String q,
                                             int page, int size) {
        User user = currentAccount.user();
        boolean queue = !mine && HANDLERS.contains(user.getRole());
        String needle = q == null || q.isBlank() ? null : "%" + q.trim().toLowerCase(Locale.ROOT) + "%";
        return PageResponse.of(repository.findAll((ticket, query, builder) -> {
            List<Predicate> wanted = new ArrayList<>();
            if (!queue) {
                wanted.add(builder.equal(ticket.get("requester").get("id"), user.getId()));
            }
            if (statuses != null && !statuses.isEmpty()) {
                wanted.add(ticket.get("status").in(statuses));
            }
            if (priority != null) {
                wanted.add(builder.equal(ticket.get("priority"), priority));
            }
            if (needle != null) {
                wanted.add(builder.or(
                        builder.like(builder.lower(ticket.get("title")), needle),
                        builder.like(builder.lower(ticket.get("ticketCode")), needle),
                        builder.like(builder.lower(ticket.get("requester").get("fullName")), needle)));
            }
            if (queue) {
                query.orderBy(
                        builder.asc(builder.selectCase(ticket.<String>get("status"))
                                .when(TicketEntity.RESOLVED, 1).when(TicketEntity.CLOSED, 1).otherwise(0)),
                        builder.asc(builder.selectCase(ticket.<String>get("priority"))
                                .when("URGENT", 0).when("HIGH", 1).when("MEDIUM", 2).otherwise(3)),
                        builder.desc(ticket.get("createdAt")));
            } else {
                query.orderBy(builder.desc(ticket.get("createdAt")));
            }
            return builder.and(wanted.toArray(Predicate[]::new));
        }, PageRequest.of(Math.max(0, page), Math.max(1, Math.min(size, MAX_PAGE)))), TicketResponse::from);
    }

    @Transactional(readOnly = true)
    public TicketRepository.QueueCounts queueCounts() {
        return repository.queueCounts(requireHandler().getId());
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
        workFeed.ticketChanged(ticket);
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
        if (!Roles.ADMIN.equals(handler.getRole())) {
            body.put("user_roles", Roles.readableBy(handler.getRole()));
        }
        return toSuggestion(askAi("/api/v1/tickets/suggest", body));
    }

    /** The masked text the handler checks and edits before anything leaves the company (ADR 0017). */
    public HelpDraft externalHelpDraft(UUID id) {
        TicketEntity ticket = beingHandled(id);
        Map<String, Object> result = askAi("/api/v1/tickets/external-help/draft", Map.of(
                "title", ticket.getTitle(), "description", ticket.getDescription(), "category", ticket.getCategory()));
        return new HelpDraft(String.valueOf(result.get("text")));
    }

    /**
     * Asks an outside LLM for general troubleshooting knowledge. The ticket's log
     * keeps who asked, which model answered and the text as it was sent. Not one
     * transaction: the model may take tens of seconds and must not hold a
     * database connection meanwhile.
     */
    public ExternalHelp askExternalAi(UUID id, String text, String tried) {
        TicketEntity ticket = beingHandled(id);
        User handler = currentAccount.user();
        Map<String, Object> result = askAi("/api/v1/tickets/external-help",
                Map.of("text", text, "tried", tried == null ? "" : tried));
        if (!Boolean.TRUE.equals(result.get("available"))) {
            boolean notAllowed = "no_provider".equals(result.get("reason"));
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE, notAllowed ? "EXTERNAL_AI_OFF" : "EXTERNAL_AI_FAILED",
                    notAllowed ? "Công ty chưa cho phép hoặc chưa cấu hình AI bên ngoài cho yêu cầu IT."
                            : "AI bên ngoài chưa trả lời được, vui lòng thử lại sau.");
        }
        String model = String.valueOf(result.get("model"));
        approvals.record(ApprovalEntity.IT, ticket.getId(), handler, "EXTERNAL_AI",
                "Mô hình " + model + ". Nội dung đã gửi: " + result.get("sent"));
        return toExternalHelp(result, model);
    }

    static ExternalHelp toExternalHelp(Map<String, Object> result, String model) {
        List<String> causes = result.get("causes") instanceof List<?> list
                ? list.stream().map(String::valueOf).toList() : List.of();
        List<HelpStep> steps = result.get("steps") instanceof List<?> list
                ? list.stream().filter(Map.class::isInstance).map(Map.class::cast)
                .map(step -> new HelpStep(String.valueOf(step.get("text")), String.valueOf(step.get("risk")))).toList()
                : List.of();
        return new ExternalHelp(causes, steps, model);
    }

    /** A ticket still being worked on, for the IT staff. */
    private TicketEntity beingHandled(UUID id) {
        requireHandler();
        TicketEntity ticket = find(id);
        if (TicketEntity.RESOLVED.equals(ticket.getStatus()) || TicketEntity.CLOSED.equals(ticket.getStatus())) {
            throw ApiException.conflict("TICKET_STATE_CHANGED", "Ticket đã xử lý xong, không cần hỏi thêm AI.");
        }
        return ticket;
    }

    private Map<String, Object> askAi(String path, Map<String, Object> body) {
        try {
            Map<String, Object> result = ai.post(path, body);
            return result == null ? Map.of() : result;
        } catch (RestClientException exception) {
            logger.error("ai-service call {} failed", path, exception);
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
        workFeed.ticketChanged(ticket);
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
        workFeed.ticketChanged(ticket);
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
        ticket.setReopenCount(ticket.getReopenCount() + 1);
        approvals.record(ApprovalEntity.IT, ticket.getId(), user, TicketEntity.REOPENED, null);
        workFeed.ticketChanged(ticket);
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
        workFeed.ticketChanged(ticket);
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
