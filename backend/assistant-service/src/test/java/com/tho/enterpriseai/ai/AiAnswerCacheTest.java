package com.tho.enterpriseai.ai;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import tools.jackson.databind.json.JsonMapper;

import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** ADR 0007: exact repeats only, keyed by role, scope and knowledge-base version. */
class AiAnswerCacheTest {

    @SuppressWarnings("unchecked")
    private final ValueOperations<String, String> values = mock(ValueOperations.class);
    private final StringRedisTemplate redis = mock(StringRedisTemplate.class);
    private final Map<String, String> store = new HashMap<>();
    private AiAnswerCache cache;

    @BeforeEach
    void setUp() {
        when(redis.opsForValue()).thenReturn(values);
        when(values.get(anyString())).thenAnswer(call -> store.get(call.<String>getArgument(0)));
        org.mockito.Mockito.doAnswer(call -> store.put(call.getArgument(0), call.getArgument(1)))
                .when(values).set(anyString(), anyString(), any(Duration.class));
        when(values.increment(AiAnswerCache.VERSION_KEY)).thenAnswer(call -> {
            long next = Long.parseLong(store.getOrDefault(AiAnswerCache.VERSION_KEY, "0")) + 1;
            store.put(AiAnswerCache.VERSION_KEY, Long.toString(next));
            return next;
        });
        cache = new AiAnswerCache(redis, JsonMapper.builder().build(), true, 24);
    }

    private static Map<String, Object> ask(String query) {
        return new HashMap<>(Map.of("query", query, "top_k", 3));
    }

    private static Map<String, Object> answered() {
        return Map.of("answer", "Tối đa 12 ngày.", "citations", List.of(Map.of("chunk_id", "c1")),
                "model_used", "groq:m");
    }

    @Test
    void theSameQuestionWrittenDifferentlyIsServed() {
        cache.put(cache.version(), "EMPLOYEE", ask("Nghỉ phép năm  bao nhiêu ngày?"), answered());

        assertEquals("Tối đa 12 ngày.",
                cache.get(cache.version(), "EMPLOYEE", ask("nghỉ phép năm bao nhiêu ngày")).orElseThrow().get("answer"));
        assertTrue(cache.get(cache.version(), "EMPLOYEE", ask("Nghỉ ốm bao nhiêu ngày?")).isEmpty());
    }

    @Test
    void anotherRoleOrScopeOrKnowledgeVersionMisses() {
        cache.put(cache.version(), "EMPLOYEE", ask("q"), answered());

        assertTrue(cache.get(cache.version(), "MANAGER", ask("q")).isEmpty());
        Map<String, Object> scoped = ask("q");
        scoped.put("domains", List.of("nhan_su"));
        assertTrue(cache.get(cache.version(), "EMPLOYEE", scoped).isEmpty());

        cache.invalidateAll();
        assertTrue(cache.get(cache.version(), "EMPLOYEE", ask("q")).isEmpty());
    }

    @Test
    void anAnswerPreparedWhileADocumentChangedIsNotServedAfterTheChange() {
        String before = cache.version();
        cache.invalidateAll();
        cache.put(before, "EMPLOYEE", ask("q"), answered());

        assertTrue(cache.get(cache.version(), "EMPLOYEE", ask("q")).isEmpty());
    }

    @Test
    void anAnswerGivenBeforeTheAmendmentRulesRanIsNotStored() {
        Map<String, Object> early = new HashMap<>(answered());
        early.put("cacheable", false);
        cache.put(cache.version(), "EMPLOYEE", ask("q"), early);

        verify(values, never()).set(anyString(), anyString(), any(Duration.class));
    }

    @Test
    void refusalsFlaggedAnswersAndFollowUpsAreNotStored() {
        cache.put(cache.version(), "EMPLOYEE", ask("a"), Map.of("answer", "Không tìm thấy.", "citations", List.of()));
        cache.put(cache.version(), "EMPLOYEE", ask("b"), Map.of("answer", "x", "citations", List.of(1),
                "guardrail_flags", List.of("injection:ignore_instructions")));
        Map<String, Object> followUp = ask("c");
        followUp.put("history", List.of(Map.of("role", "user", "content", "trước đó")));
        cache.put(cache.version(), "EMPLOYEE", followUp, answered());

        verify(values, never()).set(anyString(), anyString(), any(Duration.class));
        assertFalse(AiAnswerCache.cacheable(followUp));
    }

    @Test
    void normalisationIsCaseSpacingAndFinalPunctuation() {
        assertEquals("điều 12 quy định gì", AiAnswerCache.normalize("  ĐIỀU 12   quy định gì ?? "));
        assertNotEquals(AiAnswerCache.normalize("Điều 12"), AiAnswerCache.normalize("Điều 13"));
    }
}
