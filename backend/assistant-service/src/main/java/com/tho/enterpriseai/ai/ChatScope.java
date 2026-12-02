package com.tho.enterpriseai.ai;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.util.Arrays;
import java.util.List;

/**
 * The chat tabs (ADR 0009), the one place that says which documents each covers.
 *
 * <p>Two kinds of label meet here: "Quy chế – Quy định" and "Tham khảo bên ngoài"
 * select by authority (how binding a document is), the others by domain. A
 * binding IT security policy is therefore found under both "Quy chế" and "IT".
 * The client sends the key only; the filters are set here, so the tabs cannot
 * drift from what is searched.
 */
public enum ChatScope {

    CHUNG("chung", "Chung", List.of(), List.of()),
    QUY_CHE("quy_che", "Quy chế – Quy định", List.of(), List.of("noi_bo_bat_buoc")),
    NHAN_SU("nhan_su", "Nhân sự", List.of("nhan_su"), List.of()),
    IT("it", "IT", List.of("cong_nghe_thong_tin"), List.of()),
    MARKETING("marketing", "Marketing – Kinh doanh", List.of("kinh_doanh_marketing"), List.of()),
    THAM_KHAO("tham_khao", "Tham khảo bên ngoài", List.of(), List.of("tham_khao_ngoai"));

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

    /** The scope of a key; a missing key is CHUNG, an unknown one is a 400. */
    public static ChatScope of(Object key) {
        if (key == null || (key instanceof String text && text.isBlank())) {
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
