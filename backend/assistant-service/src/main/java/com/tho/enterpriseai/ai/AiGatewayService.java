package com.tho.enterpriseai.ai;

import com.tho.enterpriseai.security.CurrentUser;
import com.tho.enterpriseai.security.Roles;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Applies identity, role filter, rate limit and audit to every AI call. */
@Service
public class AiGatewayService {

    private static final Logger logger = LoggerFactory.getLogger(AiGatewayService.class);
    private static final int MAX_AUDIT_QUERY_CHARS = 2000;

    // Input guardrails (OWASP LLM01/LLM10); the AI service checks the same limits.
    // 2000 = the chat box maxLength and the ai_audit_logs.query_text column.
    static final int MAX_QUERY_CHARS = 2000;
    static final int MAX_HISTORY_MESSAGES = 8;
    static final int MAX_HISTORY_CHARS = 2000;
    // Only these fields reach the AI service; anything else the client sends
    // (user_roles, a forged "system" turn, unknown options) is dropped.
    private static final Set<String> CHAT_FIELDS = Set.of(
            "query", "top_k", "document_id", "min_score", "history", "domains", "authorities", "scope");
    private static final Set<String> SEARCH_FIELDS = Set.of(
            "query", "top_k", "document_id", "min_score", "domains", "authorities");
    private static final Set<String> HISTORY_ROLES = Set.of("user", "assistant");

    private final AiGatewayClient client;
    private final AiRateLimiter rateLimiter;
    private final AiAuditLogRepository auditRepository;
    private final CurrentUser currentUser;
    private final AiAnswerCache answerCache;

    public AiGatewayService(
            AiGatewayClient client,
            AiRateLimiter rateLimiter,
            AiAuditLogRepository auditRepository,
            CurrentUser currentUser,
            AiAnswerCache answerCache
    ) {
        this.client = client;
        this.rateLimiter = rateLimiter;
        this.auditRepository = auditRepository;
        this.currentUser = currentUser;
        this.answerCache = answerCache;
    }

    public Map<String, Object> chat(Map<String, Object> request) {
        return forward("CHAT", "/api/v1/chat/ask", sanitize(request, CHAT_FIELDS), "citations", true);
    }

    public Map<String, Object> search(Map<String, Object> request) {
        return forward("SEARCH", "/api/v1/search", sanitize(request, SEARCH_FIELDS), "data", false);
    }

    /** The allowed fields only, a bounded question and a history of user/assistant turns. */
    static Map<String, Object> sanitize(Map<String, Object> request, Set<String> allowed) {
        Object rawQuery = request.get("query");
        String query = rawQuery instanceof String text ? text.strip() : "";
        if (query.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Câu hỏi không được để trống.");
        }
        if (query.length() > MAX_QUERY_CHARS) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Câu hỏi quá dài (tối đa " + MAX_QUERY_CHARS + " ký tự).");
        }
        Map<String, Object> body = new HashMap<>();
        for (String field : allowed) {
            if (request.containsKey(field)) {
                body.put(field, request.get(field));
            }
        }
        body.put("query", query);
        if (allowed.contains("history")) {
            body.put("history", sanitizeHistory(request.get("history")));
        }
        if (allowed.contains("scope") && request.containsKey("scope")) {
            // ADR 0009: the tab decides the filters; any the client sent are replaced.
            ChatScope scope = ChatScope.of(request.get("scope"));
            body.put("scope", scope.key());
            body.remove("domains");
            body.remove("authorities");
            if (!scope.domains().isEmpty()) {
                body.put("domains", scope.domains());
            }
            if (!scope.authorities().isEmpty()) {
                body.put("authorities", scope.authorities());
            }
        }
        return body;
    }

    /** The chat tabs with how many documents the current user may read in each (ADR 0009). */
    @SuppressWarnings("unchecked")
    public List<Map<String, Object>> scopes() {
        String role = currentUser.role();
        Map<String, Object> counts;
        try {
            counts = client.get("ADMIN".equals(role) ? "/api/v1/chat/scopes" : "/api/v1/chat/scopes?roles=" + role);
        } catch (RestClientException exception) {
            logger.warn("Scope counts unavailable: {}", exception.getMessage());
            counts = Map.of();
        }
        int total = counts.get("total") instanceof Number number ? number.intValue() : 0;
        Map<String, Integer> byDomain = integers(counts.get("domains"));
        Map<String, Integer> byAuthority = integers(counts.get("authorities"));
        boolean known = counts.containsKey("total");
        List<Map<String, Object>> scopes = new ArrayList<>();
        for (ChatScope scope : ChatScope.values()) {
            Map<String, Object> item = new HashMap<>();
            item.put("key", scope.key());
            item.put("label", scope.label());
            // Counts unknown (ai-service down): show every tab rather than hide them all.
            item.put("documents", known ? scope.documents(total, byDomain, byAuthority) : null);
            scopes.add(item);
        }
        return scopes;
    }

    private static Map<String, Integer> integers(Object raw) {
        Map<String, Integer> result = new HashMap<>();
        if (raw instanceof Map<?, ?> map) {
            map.forEach((key, value) -> {
                if (value instanceof Number number) {
                    result.put(String.valueOf(key), number.intValue());
                }
            });
        }
        return result;
    }

    private static List<Map<String, String>> sanitizeHistory(Object raw) {
        if (!(raw instanceof List<?> items)) {
            return List.of();
        }
        List<Map<String, String>> kept = new ArrayList<>();
        for (Object item : items) {
            if (item instanceof Map<?, ?> message
                    && message.get("role") instanceof String role
                    && HISTORY_ROLES.contains(role)
                    && message.get("content") instanceof String content) {
                kept.add(Map.of("role", role, "content",
                        content.length() > MAX_HISTORY_CHARS ? content.substring(0, MAX_HISTORY_CHARS) : content));
            }
        }
        return kept.size() > MAX_HISTORY_MESSAGES
                ? List.copyOf(kept.subList(kept.size() - MAX_HISTORY_MESSAGES, kept.size()))
                : kept;
    }

    public Map<String, Object> status() {
        Map<String, Object> result = new HashMap<>();
        try {
            result.putAll(client.get("/api/v1/search/stats"));
            result.put("status", "healthy");
        } catch (RestClientException exception) {
            logger.warn("AI service status check failed: {}", exception.getMessage());
            result.put("status", "down");
        }
        return result;
    }

    public List<AiAuditLogEntity> recentAudit(int limit) {
        return auditRepository.findAllByOrderByCreatedAtDesc(PageRequest.of(0, Math.min(Math.max(limit, 1), 200)));
    }

    private Map<String, Object> forward(
            String action,
            String path,
            Map<String, Object> request,
            String resultField,
            boolean cached
    ) {
        String email = currentUser.email();
        String role = currentUser.role();
        String query = String.valueOf(request.getOrDefault("query", ""));
        Object documentId = request.get("document_id");
        long started = System.currentTimeMillis();

        if (!rateLimiter.allow(email)) {
            audit(email, role, action, query, documentId, "RATE_LIMITED", null, 0, started);
            throw new ResponseStatusException(
                    HttpStatus.TOO_MANY_REQUESTS, "Bạn gửi quá nhiều yêu cầu, vui lòng thử lại sau một phút.");
        }

        // ADR 0007: an exact repeat of a standalone question, same role, same
        // scope, same knowledge-base version: no retrieval and no LLM call.
        String version = cached ? answerCache.version() : null;
        if (cached) {
            var hit = answerCache.get(version, role, request);
            if (hit.isPresent()) {
                Map<String, Object> response = new HashMap<>(hit.get());
                response.put("cached", true);
                response.put("execution_time_ms", System.currentTimeMillis() - started);
                Object results = response.get(resultField);
                audit(email, role, action, query, documentId, "OK", "cache:" + response.get("model_used"),
                        results instanceof List<?> list ? list.size() : 0, started, null);
                return response;
            }
        }

        Map<String, Object> body = new HashMap<>(request);
        // The client never chooses its own roles; ADMIN alone sees every document,
        // other roles also read what the roles they inherit from may read.
        body.remove("user_roles");
        if (!Roles.ADMIN.equals(role)) {
            body.put("user_roles", Roles.readableBy(role));
        }

        try {
            Map<String, Object> response = client.post(path, body);
            Object results = response == null ? null : response.get(resultField);
            Object model = response == null ? null : response.get("model_used");
            audit(email, role, action, query, documentId, "OK",
                    model == null ? null : model.toString(),
                    results instanceof List<?> list ? list.size() : 0,
                    started, flags(response));
            if (cached) {
                answerCache.put(version, role, request, response);
            }
            return response;
        } catch (RestClientException exception) {
            logger.error("AI gateway {} failed", action, exception);
            audit(email, role, action, query, documentId, "ERROR", null, 0, started);
            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY, "Dịch vụ AI đang gặp sự cố, vui lòng thử lại sau.");
        }
    }

    private void audit(
            String email,
            String role,
            String action,
            String query,
            Object documentId,
            String status,
            String model,
            int resultCount,
            long started
    ) {
        audit(email, role, action, query, documentId, status, model, resultCount, started, null);
    }

    private void audit(
            String email,
            String role,
            String action,
            String query,
            Object documentId,
            String status,
            String model,
            int resultCount,
            long started,
            String guardrailFlags
    ) {
        try {
            auditRepository.save(AiAuditLogEntity.builder()
                    .userEmail(email)
                    .userRole(role)
                    .action(action)
                    // Others read the audit log: personal data is masked (PiiMasker).
                    .queryText(PiiMasker.mask(query.length() > MAX_AUDIT_QUERY_CHARS
                            ? query.substring(0, MAX_AUDIT_QUERY_CHARS)
                            : query))
                    .guardrailFlags(guardrailFlags)
                    .documentId(documentId == null ? null : documentId.toString())
                    .status(status)
                    .modelUsed(model)
                    .resultCount(resultCount)
                    .latencyMs(System.currentTimeMillis() - started)
                    .createdAt(LocalDateTime.now())
                    .build());
        } catch (RuntimeException exception) {
            logger.warn("Could not write AI audit entry: {}", exception.getMessage());
        }
    }

    /** The AI service's guardrail flags as one comma-separated column, or null. */
    public static String flags(Map<String, Object> response) {
        if (response == null || !(response.get("guardrail_flags") instanceof List<?> list) || list.isEmpty()) {
            return null;
        }
        String joined = String.join(",", list.stream().map(String::valueOf).toList());
        return joined.length() > 500 ? joined.substring(0, 500) : joined;
    }
}
