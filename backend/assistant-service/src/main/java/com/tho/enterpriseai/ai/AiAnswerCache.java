package com.tho.enterpriseai.ai;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.text.Normalizer;
import java.time.Duration;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;

/**
 * Answers to a question already asked (ADR 0007), in Redis.
 *
 * <p>Only exact repeats are served: the question after case, accent form,
 * spacing and final punctuation are normalised. Two questions that differ by
 * one word ("nghỉ phép" / "nghỉ ốm") can need different answers, so similar
 * questions always go through retrieval again.
 *
 * <p>The key holds everything the answer depends on: the user's role (which
 * documents they may read), the scope filters and the knowledge-base version.
 * Any change to the documents the assistant may cite bumps that version, so a
 * cached answer never outlives the text it quotes. Only standalone questions
 * (no earlier turns), answered with citations and without guardrail flags are
 * stored. A Redis outage only turns the cache off.
 */
@Component
public class AiAnswerCache {

    private static final Logger logger = LoggerFactory.getLogger(AiAnswerCache.class);
    static final String VERSION_KEY = "ai:answers:version";
    private static final String PREFIX = "ai:answers:";
    /** Request fields besides the question that change the answer. */
    private static final List<String> SCOPE_FIELDS = List.of(
            "top_k", "document_id", "min_score", "domains", "authorities", "scope");

    private final StringRedisTemplate redis;
    private final ObjectMapper json;
    private final boolean enabled;
    private final Duration ttl;

    public AiAnswerCache(
            StringRedisTemplate redis,
            ObjectMapper json,
            @Value("${app.ai.answer-cache.enabled:true}") boolean enabled,
            @Value("${app.ai.answer-cache.ttl-hours:24}") long ttlHours
    ) {
        this.redis = redis;
        this.json = json;
        this.enabled = enabled;
        this.ttl = Duration.ofHours(ttlHours);
    }

    /** A cacheable request: a question with no conversation before it. */
    public static boolean cacheable(Map<String, Object> request) {
        return !(request.get("history") instanceof List<?> history) || history.isEmpty();
    }

    /**
     * The knowledge-base version now, or null when Redis is down. Read once, before
     * the question is answered: an answer prepared while a document changed is then
     * stored under the version it was read from, not the new one.
     */
    public String version() {
        try {
            return Optional.ofNullable(redis.opsForValue().get(VERSION_KEY)).orElse("0");
        } catch (DataAccessException exception) {
            logger.warn("Answer cache version unavailable: {}", exception.getMessage());
            return null;
        }
    }

    public Optional<Map<String, Object>> get(String version, String role, Map<String, Object> request) {
        if (!enabled || version == null || !cacheable(request)) {
            return Optional.empty();
        }
        try {
            String stored = redis.opsForValue().get(key(version, role, request));
            if (stored == null) {
                return Optional.empty();
            }
            return Optional.of(json.readValue(stored, new TypeReference<Map<String, Object>>() { }));
        } catch (DataAccessException | JacksonException exception) {
            logger.warn("Answer cache read skipped: {}", exception.getMessage());
            return Optional.empty();
        }
    }

    public void put(String version, String role, Map<String, Object> request, Map<String, Object> response) {
        if (!enabled || version == null || !cacheable(request) || !worthKeeping(response)) {
            return;
        }
        try {
            redis.opsForValue().set(key(version, role, request), json.writeValueAsString(response), ttl);
        } catch (DataAccessException | JacksonException exception) {
            logger.warn("Answer cache write skipped: {}", exception.getMessage());
        }
    }

    /** Called whenever a document the assistant may cite is added, changed or removed. */
    public void invalidateAll() {
        try {
            redis.opsForValue().increment(VERSION_KEY);
        } catch (DataAccessException exception) {
            logger.warn("Answer cache invalidation failed: {}", exception.getMessage());
        }
    }

    static boolean worthKeeping(Map<String, Object> response) {
        return response != null
                && response.get("answer") instanceof String answer && !answer.isBlank()
                && response.get("citations") instanceof List<?> cited && !cited.isEmpty()
                && AiGatewayService.flags(response) == null
                // ai-service has yet to mark the articles a new upload amends.
                && !Boolean.FALSE.equals(response.get("cacheable"));
    }

    /** Lower case, NFC, single spaces, no final punctuation. */
    static String normalize(String question) {
        String text = Normalizer.normalize(question == null ? "" : question, Normalizer.Form.NFC)
                .toLowerCase(Locale.ROOT)
                .replaceAll("\\s+", " ")
                .strip();
        return text.replaceAll("[\\s?.!…]+$", "");
    }

    private static String key(String version, String role, Map<String, Object> request) {
        Map<String, Object> scope = new TreeMap<>();
        for (String field : SCOPE_FIELDS) {
            Object value = request.get(field);
            if (value instanceof List<?> list) {
                value = list.stream().map(String::valueOf).sorted().toList();
            }
            if (value != null) {
                scope.put(field, String.valueOf(value));
            }
        }
        String material = version + "\n" + role + "\n" + normalize(String.valueOf(request.get("query")))
                + "\n" + scope;
        return PREFIX + sha256(material);
    }

    private static String sha256(String text) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(text.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException(exception);
        }
    }
}
