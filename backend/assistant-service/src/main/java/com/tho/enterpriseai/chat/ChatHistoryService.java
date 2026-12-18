package com.tho.enterpriseai.chat;

import com.tho.enterpriseai.ai.AiGatewayService;
import com.tho.enterpriseai.security.CurrentUser;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Server-side chat history (ADR 0005).
 *
 * <ul>
 *   <li>Every answer is stored with the passages it cited, as they read then.</li>
 *   <li>The conversation context sent to the AI is rebuilt from this history,
 *       never taken from the browser, so a forged earlier turn cannot steer the
 *       model (OWASP LLM01).</li>
 *   <li>A user reads, rates and deletes only their own conversations; history
 *       older than {@code app.chat.retention-days} is deleted every night.</li>
 * </ul>
 */
@Service
public class ChatHistoryService {

    private static final Logger logger = LoggerFactory.getLogger(ChatHistoryService.class);
    /** Earlier turns sent with a question: the last two questions and answers. */
    static final int CONTEXT_MESSAGES = 2;
    private static final int MAX_SESSIONS_LISTED = 100;

    private final AiGatewayService gateway;
    private final ChatSessionRepository sessions;
    private final ChatMessageRepository messages;
    private final ChatCitationRepository citations;
    private final CurrentUser currentUser;
    private final QaSuggestionService suggestions;
    private final int retentionDays;

    public ChatHistoryService(
            AiGatewayService gateway,
            ChatSessionRepository sessions,
            ChatMessageRepository messages,
            ChatCitationRepository citations,
            CurrentUser currentUser,
            QaSuggestionService suggestions,
            @Value("${app.chat.retention-days:365}") int retentionDays
    ) {
        this.suggestions = suggestions;
        this.gateway = gateway;
        this.sessions = sessions;
        this.messages = messages;
        this.citations = citations;
        this.currentUser = currentUser;
        this.retentionDays = retentionDays;
    }

    // ------------------------------------------------------------------- ask

    @Transactional
    public Map<String, Object> ask(Map<String, Object> request) {
        String email = currentUser.email();
        ChatSessionEntity session = request.get("session_id") instanceof String raw && !raw.isBlank()
                ? ownSession(parseId(raw), email)
                : null;

        Map<String, Object> body = new HashMap<>(request);
        body.remove("session_id");
        // ADR 0009: a conversation stays in its tab; a follow-up is searched in
        // the same scope whatever the client sends.
        // A conversation saved in a former topic tab continues in "Chung" (ChatScope.of).
        String scope = com.tho.enterpriseai.ai.ChatScope.of(
                session == null ? request.get("scope") : session.getScope()).key();
        body.put("scope", scope);
        body.put("history", session == null ? List.of() : contextOf(session.getId()));

        Map<String, Object> response = gateway.chat(body);  // sanitises, rate-limits, audits
        LocalDateTime now = LocalDateTime.now();
        String question = String.valueOf(request.get("query")).strip();
        if (session == null) {
            session = sessions.save(ChatSessionEntity.builder()
                    .id(UUID.randomUUID())
                    .userEmail(email)
                    .title(question.length() > 200 ? question.substring(0, 197) + "…" : question)
                    .scope(scope)
                    .createdAt(now)
                    .updatedAt(now)
                    .build());
        } else {
            session.setUpdatedAt(now);
            sessions.save(session);
        }

        List<Map<String, Object>> cited = listOfMaps(response.get("citations"));
        ChatMessageEntity message = messages.save(ChatMessageEntity.builder()
                .id(UUID.randomUUID())
                .sessionId(session.getId())
                .question(question.length() > 2000 ? question.substring(0, 2000) : question)
                .answer(String.valueOf(response.getOrDefault("answer", "")))
                .status(cited.isEmpty() ? ChatMessageEntity.REFUSED : ChatMessageEntity.ANSWERED)
                .modelUsed(truncate(response.get("model_used"), 128))
                .verified(response.get("verified") instanceof Boolean flag ? flag : null)
                .latencyMs(response.get("execution_time_ms") instanceof Number ms ? ms.longValue() : 0L)
                .guardrailFlags(AiGatewayService.flags(response))
                .createdAt(now)
                .build());
        citations.saveAll(cited.stream().map(item -> ChatCitationEntity.builder()
                .id(UUID.randomUUID())
                .messageId(message.getId())
                .citationIndex(item.get("index") instanceof Number index ? index.intValue() : 0)
                .chunkId(String.valueOf(item.get("chunk_id")))
                .documentId(truncate(item.get("document_id"), 64))
                .documentVersionId(truncate(item.get("version_id"), 64))
                .title(truncate(item.get("title"), 255))
                .pages(truncate(item.get("pages"), 64))
                .sectionPath(item.get("section_path") instanceof List<?> path
                        ? truncate(path.stream().map(String::valueOf).collect(Collectors.joining(" > ")), 1000)
                        : null)
                .snippet(String.valueOf(item.getOrDefault("snippet", "")))
                .sourceType(truncate(item.get("source_type"), 16))
                .sourceUri(truncate(item.get("source_uri"), 1024))
                .authority(truncate(item.get("authority"), 32))
                .score(item.get("score") instanceof Number score && Double.isFinite(score.doubleValue())
                        ? score.doubleValue() : null)
                .build()).toList());

        Map<String, Object> result = new HashMap<>(response);
        result.put("session_id", session.getId().toString());
        result.put("message_id", message.getId().toString());
        return result;
    }

    /** The last questions and answers of a conversation, oldest first. */
    List<Map<String, String>> contextOf(UUID sessionId) {
        List<ChatMessageEntity> recent = new ArrayList<>(messages.findBySessionIdOrderByCreatedAtDesc(
                sessionId, PageRequest.of(0, CONTEXT_MESSAGES)));
        java.util.Collections.reverse(recent);
        List<Map<String, String>> turns = new ArrayList<>();
        for (ChatMessageEntity item : recent) {
            turns.add(Map.of("role", "user", "content", item.getQuestion()));
            turns.add(Map.of("role", "assistant", "content", item.getAnswer()));
        }
        return turns;
    }

    // ------------------------------------------------------------- read, rate

    public List<Map<String, Object>> mySessions() {
        String email = currentUser.email();
        return sessions.findByUserEmailOrderByUpdatedAtDesc(email, PageRequest.of(0, MAX_SESSIONS_LISTED)).stream()
                .map(session -> Map.<String, Object>of(
                        "id", session.getId().toString(),
                        "title", session.getTitle(),
                        "createdAt", session.getCreatedAt().toString(),
                        "updatedAt", session.getUpdatedAt().toString(),
                        "scope", session.getScope(),
                        "messageCount", messages.countBySessionId(session.getId())))
                .toList();
    }

    public Map<String, Object> session(UUID id) {
        ChatSessionEntity session = ownSession(id, currentUser.email());
        List<ChatMessageEntity> items = messages.findBySessionIdOrderByCreatedAtAsc(id);
        Map<UUID, List<Map<String, Object>>> citedBy = citations
                .findByMessageIdInOrderByCitationIndexAsc(items.stream().map(ChatMessageEntity::getId).toList())
                .stream()
                .collect(Collectors.groupingBy(ChatCitationEntity::getMessageId,
                        Collectors.mapping(ChatHistoryService::citationView, Collectors.toList())));
        List<Map<String, Object>> views = items.stream().map(item -> {
            Map<String, Object> view = new HashMap<>();
            view.put("id", item.getId().toString());
            view.put("question", item.getQuestion());
            view.put("answer", item.getAnswer());
            view.put("status", item.getStatus());
            view.put("modelUsed", item.getModelUsed());
            view.put("verified", item.getVerified());
            view.put("latencyMs", item.getLatencyMs());
            view.put("feedback", item.getFeedback());
            view.put("createdAt", item.getCreatedAt().toString());
            view.put("citations", citedBy.getOrDefault(item.getId(), List.of()));
            return view;
        }).toList();
        return Map.of("id", session.getId().toString(), "title", session.getTitle(),
                "scope", session.getScope(), "messages", views);
    }

    @Transactional
    public void feedback(UUID messageId, int value, String note) {
        if (value != 1 && value != -1) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Đánh giá chỉ nhận 1 (đúng) hoặc -1 (sai).");
        }
        ChatMessageEntity message = messages.findById(messageId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy câu trả lời."));
        ownSession(message.getSessionId(), currentUser.email());
        message.setFeedback((short) value);
        message.setFeedbackNote(note == null || note.isBlank() ? null : truncate(note.strip(), 1000));
        messages.save(message);
        suggestions.onFeedback(message, value);  // ADR 0008: 👍 offers it to reviewers
    }

    @Transactional
    public void delete(UUID id) {
        sessions.delete(ownSession(id, currentUser.email()));
    }

    @Transactional
    public int deleteAll() {
        return sessions.deleteByUserEmail(currentUser.email());
    }

    /** Nightly retention (Law 91/2025: keep personal data only as long as needed). */
    @Scheduled(cron = "${app.chat.retention-cron:0 30 3 * * *}")
    @Transactional
    public void purgeExpired() {
        int deleted = sessions.deleteOlderThan(LocalDateTime.now().minusDays(retentionDays));
        if (deleted > 0) {
            logger.info("Deleted {} chat sessions older than {} days", deleted, retentionDays);
        }
    }

    // --------------------------------------------------------------- helpers

    private ChatSessionEntity ownSession(UUID id, String email) {
        // Someone else's conversation looks the same as a missing one.
        return sessions.findByIdAndUserEmail(id, email)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy cuộc trò chuyện."));
    }

    private static UUID parseId(String raw) {
        try {
            return UUID.fromString(raw.strip());
        } catch (IllegalArgumentException exception) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Mã cuộc trò chuyện không hợp lệ.");
        }
    }

    private static Map<String, Object> citationView(ChatCitationEntity item) {
        Map<String, Object> view = new HashMap<>();
        view.put("index", item.getCitationIndex());
        view.put("chunk_id", item.getChunkId());
        view.put("document_id", item.getDocumentId());
        view.put("version_id", item.getDocumentVersionId());
        view.put("title", item.getTitle());
        view.put("pages", item.getPages());
        view.put("section_path", item.getSectionPath() == null ? List.of() : List.of(item.getSectionPath().split(" > ")));
        view.put("snippet", item.getSnippet());
        view.put("source_type", item.getSourceType());
        view.put("source_uri", item.getSourceUri());
        view.put("authority", item.getAuthority());
        // A citation saved before scores were kept has none: left out rather than shown as 0.
        if (item.getScore() != null) {
            view.put("score", item.getScore());
        }
        return view;
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> listOfMaps(Object value) {
        if (!(value instanceof List<?> list)) {
            return List.of();
        }
        return list.stream().filter(Map.class::isInstance).map(item -> (Map<String, Object>) item).toList();
    }

    private static String truncate(Object value, int max) {
        if (value == null) {
            return null;
        }
        String text = String.valueOf(value);
        return text.length() > max ? text.substring(0, max) : text;
    }
}
