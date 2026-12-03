package com.tho.enterpriseai.ai;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.util.Arrays;
import java.util.List;
import java.util.Set;

/**
 * The scope of a question (ADR 0009). Since 2026-12-03 there is one: "Chung", every
 * document the user may read, internal rules first (rag_service: internal
 * candidates, answer_policy) and outside references labelled as such. Tabs by topic
 * or by authority were dropped: employees cannot know which kind of document holds
 * an answer, and who may read what is the job of the access labels. The enum stays
 * so a scope could be added back without touching the clients.
 */
public enum ChatScope {

    CHUNG("chung", "Chung", List.of(), List.of());

    /** Keys of the former tabs; conversations saved in them continue in "Chung". */
    private static final Set<String> RETIRED_KEYS = Set.of("quy_che", "nhan_su", "it", "marketing", "tham_khao");

    private final String key;
    private final String label;
    private final List<String> domains;
    private final List<String> authorities;

    ChatScope(String key, String label, List<String> domains, List<String> authorities) {
        this.key = key;
        this.label = label;
        this.domains = domains;
        this.authorities = authorities;
    }

    public String key() {
        return key;
    }

    public String label() {
        return label;
    }

    public List<String> domains() {
        return domains;
    }

    public List<String> authorities() {
        return authorities;
    }

    /** The scope of a key; a missing key or a former tab is CHUNG, an unknown one is a 400. */
    public static ChatScope of(Object key) {
        if (key == null || (key instanceof String text && (text.isBlank() || RETIRED_KEYS.contains(text)))) {
            return CHUNG;
        }
        return Arrays.stream(values())
                .filter(scope -> scope.key.equals(key))
                .findFirst()
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.BAD_REQUEST, "Phạm vi hỏi đáp không hợp lệ."));
    }

    /** Readable documents in this scope, from the ai-service counts per label. */
    public int documents(int total, java.util.Map<String, Integer> byDomain, java.util.Map<String, Integer> byAuthority) {
        if (!domains.isEmpty()) {
            return domains.stream().mapToInt(domain -> byDomain.getOrDefault(domain, 0)).sum();
        }
        if (!authorities.isEmpty()) {
            return authorities.stream().mapToInt(authority -> byAuthority.getOrDefault(authority, 0)).sum();
        }
        return total;
    }
}
