package com.tho.enterpriseai.chat;

import com.tho.enterpriseai.security.CurrentUser;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** ADR 0008: 👍 answers become masked suggestions; another person accepts them as regression questions. */
class QaSuggestionServiceTest {

    private final QaSuggestionRepository suggestions = mock(QaSuggestionRepository.class);
    private final ChatMessageRepository messages = mock(ChatMessageRepository.class);
    private final ChatSessionRepository sessions = mock(ChatSessionRepository.class);
    private final ChatCitationRepository citations = mock(ChatCitationRepository.class);
    private final CurrentUser user = mock(CurrentUser.class);
    private final QaSuggestionService service =
            new QaSuggestionService(suggestions, messages, sessions, citations, user);

    private ChatMessageEntity message;

    @BeforeEach
    void setUp() {
        ChatSessionEntity session = ChatSessionEntity.builder().id(UUID.randomUUID())
                .userEmail("nva@congty.vn").title("t").createdAt(LocalDateTime.now()).updatedAt(LocalDateTime.now())
                .build();
        message = ChatMessageEntity.builder().id(UUID.randomUUID()).sessionId(session.getId())
                .question("Tôi là nva@congty.vn, SĐT 0912345678: nghỉ phép năm bao nhiêu ngày?")
                .answer("Người lao động được nghỉ 12 ngày [1].").status(ChatMessageEntity.ANSWERED)
                .latencyMs(10).createdAt(LocalDateTime.now()).build();
        when(messages.findById(message.getId())).thenReturn(Optional.of(message));
        when(sessions.findById(session.getId())).thenReturn(Optional.of(session));
        when(suggestions.findByMessageId(any())).thenReturn(Optional.empty());
        when(suggestions.save(any())).thenAnswer(call -> call.getArgument(0));
        when(citations.findByMessageIdInOrderByCitationIndexAsc(List.of(message.getId()))).thenReturn(List.of(
                ChatCitationEntity.builder().chunkId("chk-1").title("Nội quy").snippet("s").build(),
                ChatCitationEntity.builder().chunkId("chk-2").title("Nội quy").snippet("s").build()));
    }

    private QaSuggestionEntity suggested() {
        service.onFeedback(message, 1);
        ArgumentCaptor<QaSuggestionEntity> saved = ArgumentCaptor.forClass(QaSuggestionEntity.class);
        verify(suggestions).save(saved.capture());
        return saved.getValue();
    }

    @Test
    void aThumbsUpBecomesAPendingSuggestionWithPersonalDataMasked() {
        QaSuggestionEntity suggestion = suggested();

        assertEquals(QaSuggestionEntity.PENDING, suggestion.getStatus());
        assertEquals("chk-1,chk-2", suggestion.getChunkIds());
        assertEquals("Nội quy", suggestion.getDocumentTitles());
        assertFalse(suggestion.getQuestion().contains("nva@congty.vn"));
        assertFalse(suggestion.getQuestion().contains("0912345678"));
    }

    @Test
    void refusalsAreNotSuggestedAndAThumbsDownWithdrawsAPendingOne() {
        message.setStatus(ChatMessageEntity.REFUSED);
        service.onFeedback(message, 1);
        verify(suggestions, never()).save(any());

        QaSuggestionEntity pending = QaSuggestionEntity.builder().id(UUID.randomUUID())
                .messageId(message.getId()).status(QaSuggestionEntity.PENDING).build();
        when(suggestions.findByMessageId(message.getId())).thenReturn(Optional.of(pending));
        service.onFeedback(message, -1);
        verify(suggestions).delete(pending);
    }

    @Test
    void theAskerCannotAcceptTheirOwnQuestionAndARejectionNeedsAReason() {
        QaSuggestionEntity suggestion = suggested();
        when(suggestions.findById(suggestion.getId())).thenReturn(Optional.of(suggestion));

        when(user.email()).thenReturn("NVA@congty.vn");
        ResponseStatusException own = assertThrows(ResponseStatusException.class,
                () -> service.review(suggestion.getId(), true, null));
        assertEquals(HttpStatus.FORBIDDEN, HttpStatus.valueOf(own.getStatusCode().value()));

        when(user.email()).thenReturn("manager@congty.vn");
        ResponseStatusException noReason = assertThrows(ResponseStatusException.class,
                () -> service.review(suggestion.getId(), false, " "));
        assertEquals(HttpStatus.BAD_REQUEST, HttpStatus.valueOf(noReason.getStatusCode().value()));
        assertEquals(QaSuggestionEntity.PENDING, suggestion.getStatus());
    }

    @Test
    void anAcceptedSuggestionIsExportedAsABenchmarkQuestion() {
        QaSuggestionEntity suggestion = suggested();
        when(suggestions.findById(suggestion.getId())).thenReturn(Optional.of(suggestion));
        when(user.email()).thenReturn("manager@congty.vn");

        service.review(suggestion.getId(), true, "đúng Điều 7");
        assertThrows(ResponseStatusException.class, () -> service.review(suggestion.getId(), true, null));
        when(suggestions.findByStatusOrderByCreatedAtDesc(any(), any())).thenReturn(List.of(suggestion));
        Map<String, Object> item = service.exportAccepted().get(0);

        assertEquals(List.of("chk-1", "chk-2"), item.get("gold_chunk_ids"));
        assertEquals(QaSuggestionService.GROUP, item.get("group"));
        assertTrue(((String) item.get("id")).startsWith("u"));
        assertEquals("manager@congty.vn", suggestion.getReviewedBy());
    }
}
