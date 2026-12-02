package com.tho.enterpriseai.ai;

import jakarta.persistence.EntityManager;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Numbers an administrator watches on the AI assistant (ADR 0005): volume,
 * refusals, errors, latency, guardrail flags, user ratings, the questions the
 * knowledge base cannot answer (missing documents) and the most cited documents.
 * Question text is masked (PiiMasker) before it leaves this service.
 */
@Service
public class AiMonitoringService {

    private final EntityManager entityManager;

    public AiMonitoringService(EntityManager entityManager) {
        this.entityManager = entityManager;
    }

    public Map<String, Object> summary(int days) {
        int window = Math.min(Math.max(days, 1), 365);
        LocalDateTime since = LocalDateTime.now().minusDays(window);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("days", window);

        Object[] audit = (Object[]) entityManager.createNativeQuery(
                "SELECT count(*), "
                        + "count(*) FILTER (WHERE status = 'ERROR'), "
                        + "count(*) FILTER (WHERE status = 'RATE_LIMITED'), "
                        + "count(*) FILTER (WHERE guardrail_flags IS NOT NULL), "
                        + "coalesce(avg(latency_ms) FILTER (WHERE status = 'OK'), 0), "
                        + "coalesce(percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) "
                        + "         FILTER (WHERE status = 'OK'), 0), "
                        // ADR 0007: answers served from the cache are audited as "cache:<model>".
                        + "count(*) FILTER (WHERE model_used LIKE 'cache:%') "
                        + "FROM ai_audit_logs WHERE action = 'CHAT' AND created_at >= :since")
                .setParameter("since", since).getSingleResult();
        result.put("questions", number(audit[0]));
        result.put("errors", number(audit[1]));
        result.put("rateLimited", number(audit[2]));
        result.put("flagged", number(audit[3]));
        result.put("avgLatencyMs", Math.round(((Number) audit[4]).doubleValue()));
        result.put("p95LatencyMs", Math.round(((Number) audit[5]).doubleValue()));
        result.put("cacheHits", number(audit[6]));

        Object[] chat = (Object[]) entityManager.createNativeQuery(
                "SELECT count(*), "
                        + "count(*) FILTER (WHERE status = 'REFUSED'), "
                        + "count(*) FILTER (WHERE feedback = 1), "
                        + "count(*) FILTER (WHERE feedback = -1) "
                        + "FROM chat_messages WHERE created_at >= :since")
                .setParameter("since", since).getSingleResult();
        long recorded = number(chat[0]);
        result.put("recorded", recorded);
        result.put("refused", number(chat[1]));
        result.put("refusalRate", recorded == 0 ? 0.0 : Math.round(1000.0 * number(chat[1]) / recorded) / 1000.0);
        result.put("helpful", number(chat[2]));
        result.put("wrong", number(chat[3]));

        // Questions the knowledge base could not answer: candidates for new documents.
        List<Map<String, Object>> gaps = new ArrayList<>();
        for (Object row : entityManager.createNativeQuery(
                        "SELECT lower(question) AS q, count(*) AS n FROM chat_messages "
                                + "WHERE status = 'REFUSED' AND created_at >= :since "
                                + "GROUP BY lower(question) ORDER BY n DESC, q LIMIT 10")
                .setParameter("since", since).getResultList()) {
            Object[] cells = (Object[]) row;
            gaps.add(Map.of("question", PiiMasker.mask(String.valueOf(cells[0])), "count", number(cells[1])));
        }
        result.put("unanswered", gaps);

        List<Map<String, Object>> cited = new ArrayList<>();
        for (Object row : entityManager.createNativeQuery(
                        "SELECT coalesce(c.title, c.document_id) AS doc, c.authority, count(*) AS n "
                                + "FROM chat_citations c JOIN chat_messages m ON m.id = c.message_id "
                                + "WHERE m.created_at >= :since GROUP BY 1, 2 ORDER BY n DESC LIMIT 10")
                .setParameter("since", since).getResultList()) {
            Object[] cells = (Object[]) row;
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("document", cells[0]);
            item.put("authority", cells[1]);
            item.put("count", number(cells[2]));
            cited.add(item);
        }
        result.put("mostCited", cited);
        return result;
    }

    private static long number(Object value) {
        return value instanceof Number number ? number.longValue() : 0L;
    }
}
