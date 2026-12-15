package com.tho.enterpriseai.document;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.util.Set;

/**
 * Governance vocabulary of a document (migration V7, ADR 0003). The same codes
 * travel to the AI service as chunk metadata and to Neo4j as Document properties.
 */
public final class DocumentLabels {

    /** Binding internal rule (regulation, charter, policy): cited verbatim, wins a conflict. */
    public static final String AUTHORITY_BINDING = "noi_bo_bat_buoc";
    /** Internal guidance (procedure, how-to, training). */
    public static final String AUTHORITY_GUIDANCE = "noi_bo_huong_dan";
    /** External reference (standard, handbook, public page): never overrides an internal rule. */
    public static final String AUTHORITY_EXTERNAL = "tham_khao_ngoai";
    public static final Set<String> AUTHORITIES = Set.of(AUTHORITY_BINDING, AUTHORITY_GUIDANCE, AUTHORITY_EXTERNAL);

    public static final String DOMAIN_GENERAL = "chung";
    public static final Set<String> DOMAINS = Set.of(
            "nhan_su", "quan_tri", "cong_nghe_thong_tin", "kinh_doanh_marketing",
            "tai_chinh_ke_toan", "van_hanh", "phap_che", DOMAIN_GENERAL);

    /** Confidential: only providers approved for it (by default the local model). */
    public static final String SENSITIVITY_CONFIDENTIAL = "mat";
    public static final String SENSITIVITY_INTERNAL = "noi_bo";
    public static final String SENSITIVITY_PUBLIC = "cong_khai";
    public static final Set<String> SENSITIVITIES = Set.of(
            SENSITIVITY_CONFIDENTIAL, SENSITIVITY_INTERNAL, SENSITIVITY_PUBLIC);

    public static final String ACTIVE = "ACTIVE";
    public static final String RETIRED = "RETIRED";

    public static final String REVIEW_PENDING = "PENDING_REVIEW";
    public static final String REVIEW_APPROVED = "APPROVED";
    public static final String REVIEW_REJECTED = "REJECTED";

    /** What an uploaded version is to the documents already there (ADR 0021). */
    public static final String RELATION_NEW = "NEW";
    public static final String RELATION_DUPLICATE = "DUPLICATE";
    public static final String RELATION_NEW_VERSION = "NEW_VERSION";
    public static final String RELATION_OLD_VERSION = "OLD_VERSION";
    public static final String RELATION_AMENDS = "AMENDS";
    public static final Set<String> RELATIONS = Set.of(RELATION_NEW, RELATION_DUPLICATE,
            RELATION_NEW_VERSION, RELATION_OLD_VERSION, RELATION_AMENDS);

    /** Months until a document is due for its periodic review. */
    public static final int REVIEW_PERIOD_MONTHS = 12;

    private DocumentLabels() {
    }

    /** The given value, or the default when blank; an unknown code is a 400. */
    public static String check(String value, Set<String> allowed, String fallback, String field) {
        if (value == null || value.isBlank()) {
            return fallback;
        }
        String clean = value.trim();
        if (!allowed.contains(clean)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    field + " không hợp lệ: " + clean + ". Giá trị cho phép: " + String.join(", ", allowed.stream().sorted().toList()));
        }
        return clean;
    }

    /** Default authority for the legacy category picked in the upload form. */
    public static String authorityFor(String category) {
        if ("Tham khảo".equals(category)) {
            return AUTHORITY_EXTERNAL;
        }
        return "Hướng dẫn".equals(category) ? AUTHORITY_GUIDANCE : AUTHORITY_BINDING;
    }

    /** Default domain for the legacy category picked in the upload form. */
    public static String domainFor(String category) {
        return "Chính sách IT".equals(category) ? "cong_nghe_thong_tin" : DOMAIN_GENERAL;
    }
}
