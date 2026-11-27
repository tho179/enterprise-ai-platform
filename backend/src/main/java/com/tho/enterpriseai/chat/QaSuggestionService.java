package com.tho.enterpriseai.chat;

import com.tho.enterpriseai.ai.PiiMasker;
import com.tho.enterpriseai.security.CurrentUser;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Feedback loop with a human in it (ADR 0008).
 *
 * <p>An answer rated 👍 becomes a suggestion: question and answer with personal
 * data masked, and the passages it cited. A reviewer (manager or admin, never
 * the person who asked) accepts it as a regression question whose gold is
 * those passages, or rejects it. Accepted questions are exported in the
 * benchmark format; they test the assistant, they are never cited by it.
 */
@Service
public class QaSuggestionService {

    static final String GROUP = "tu_nguoi_dung";
    private static final int MAX_LISTED = 200;

    private final QaSuggestionRepository suggestions;
    private final ChatMessageRepository messages;
    private final ChatSessionRepository sessions;
    private final ChatCitationRepository citations;
    private final CurrentUser currentUser;

    public QaSuggestionService(
            QaSuggestionRepository suggestions,
            ChatMessageRepository messages,
            ChatSessionRepository sessions,
            ChatCitationRepository citations,
            CurrentUser currentUser
    ) {
        this.suggestions = suggestions;
        this.messages = messages;
        this.sessions = sessions;
        this.citations = citations;
        this.currentUser = currentUser;
    }

    /** Called when the asker rates an answer: 👍 suggests it, 👎 withdraws a pending suggestion. */
    @Transactional
    public void onFeedback(ChatMessageEntity message, int value) {
        var existing = suggestions.findByMessageId(message.getId());
        if (value < 0) {
            existing.filter(item -> QaSuggestionEntity.PENDING.equals(item.getStatus()))
                    .ifPresent(suggestions::delete);
            return;
        }
        if (existing.isPresent() || !ChatMessageEntity.ANSWERED.equals(message.getStatus())) {
            return;
        }
        List<ChatCitationEntity> cited = citations.findByMessageIdInOrderByCitationIndexAsc(List.of(message.getId()));
        if (cited.isEmpty()) {
            return;
        }
        String chunkIds = cited.stream().map(ChatCitationEntity::getChunkId)
                .collect(Collectors.toCollection(LinkedHashSet::new)).stream()
                .collect(Collectors.joining(","));
        String titles = cited.stream().map(ChatCitationEntity::getTitle).filter(title -> title != null)
                .collect(Collectors.toCollection(LinkedHashSet::new)).stream()
                .collect(Collectors.joining(" | "));
        suggestions.save(QaSuggestionEntity.builder()
                .id(UUID.randomUUID())
                .messageId(message.getId())
                .question(truncate(PiiMasker.mask(message.getQuestion()), 2000))
                .answer(PiiMasker.mask(message.getAnswer()))
                .chunkIds(truncate(chunkIds, 2000))
                .documentTitles(titles.isEmpty() ? null : truncate(titles, 2000))
                .status(QaSuggestionEntity.PENDING)
                .createdAt(LocalDateTime.now())
                .build());
    }

    public List<Map<String, Object>> list(String status) {
        String wanted = status == null || status.isBlank() ? QaSuggestionEntity.PENDING : status.toUpperCase();
        if (!List.of(QaSuggestionEntity.PENDING, QaSuggestionEntity.ACCEPTED, QaSuggestionEntity.REJECTED)
                .contains(wanted)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Trạng thái không hợp lệ.");
        }
        return suggestions.findByStatusOrderByCreatedAtDesc(wanted, PageRequest.of(0, MAX_LISTED))
                .stream().map(QaSuggestionService::toMap).toList();
    }

    @Transactional
    public Map<String, Object> review(UUID id, boolean accept, String note) {
        QaSuggestionEntity suggestion = suggestions.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy đề xuất."));
        if (!QaSuggestionEntity.PENDING.equals(suggestion.getStatus())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Đề xuất đã được xử lý.");
        }
        if (!accept && (note == null || note.isBlank())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Vui lòng ghi lý do từ chối.");
        }
        String reviewer = currentUser.email();
        if (reviewer.equalsIgnoreCase(askerOf(suggestion))) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Không tự duyệt câu hỏi của chính mình.");
        }
        suggestion.setStatus(accept ? QaSuggestionEntity.ACCEPTED : QaSuggestionEntity.REJECTED);
        suggestion.setReviewedBy(reviewer);
        suggestion.setReviewedAt(LocalDateTime.now());
        suggestion.setReviewNote(note == null || note.isBlank() ? null : truncate(note.strip(), 1000));
        return toMap(suggestions.save(suggestion));
    }

    /** Accepted suggestions in the format of data/eval/eval_questions_kb.json. */
    public List<Map<String, Object>> exportAccepted() {
        List<Map<String, Object>> items = new ArrayList<>();
        for (QaSuggestionEntity suggestion : suggestions.findByStatusOrderByCreatedAtDesc(
                QaSuggestionEntity.ACCEPTED, PageRequest.of(0, 10_000))) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("id", "u" + suggestion.getId().toString().substring(0, 8));
            item.put("question", suggestion.getQuestion());
            item.put("ground_truth", suggestion.getAnswer());
            item.put("category", "user");
            item.put("difficulty", "user");
            item.put("document", suggestion.getDocumentTitles());
            item.put("gold_chunk_ids", Arrays.asList(suggestion.getChunkIds().split(",")));
            item.put("answer_facts", List.of());
            item.put("group", GROUP);
            items.add(item);
        }
        return items;
    }

    private String askerOf(QaSuggestionEntity suggestion) {
        return messages.findById(suggestion.getMessageId())
                .flatMap(message -> sessions.findById(message.getSessionId()))
                .map(ChatSessionEntity::getUserEmail)
                .orElse("");
    }

    private static Map<String, Object> toMap(QaSuggestionEntity suggestion) {
        Map<String, Object> map = new LinkedHashMap<>();
        map.put("id", suggestion.getId().toString());
        map.put("question", suggestion.getQuestion());
        map.put("answer", suggestion.getAnswer());
        map.put("chunkIds", Arrays.asList(suggestion.getChunkIds().split(",")));
        map.put("documentTitles", suggestion.getDocumentTitles());
        map.put("status", suggestion.getStatus());
        map.put("createdAt", suggestion.getCreatedAt());
        map.put("reviewedBy", suggestion.getReviewedBy());
        map.put("reviewedAt", suggestion.getReviewedAt());
        map.put("reviewNote", suggestion.getReviewNote());
        return map;
    }

    private static String truncate(String text, int max) {
        return text.length() > max ? text.substring(0, max) : text;
    }
}
