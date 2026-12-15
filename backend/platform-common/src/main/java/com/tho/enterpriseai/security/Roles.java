package com.tho.enterpriseai.security;

import java.util.List;
import java.util.Map;

/**
 * Role inheritance for reading documents. IT support and managers are employees,
 * and an administrator is a manager: each role reads what the roles it inherits
 * from may read. A document whose readers are "EMPLOYEE" is therefore open to
 * every account, and one for "MANAGER" to managers and administrators.
 */
public final class Roles {

    public static final String ADMIN = "ADMIN";

    private static final Map<String, List<String>> READABLE = Map.of(
            "EMPLOYEE", List.of("EMPLOYEE"),
            "IT_SUPPORT", List.of("IT_SUPPORT", "EMPLOYEE"),
            "MANAGER", List.of("MANAGER", "EMPLOYEE"),
            ADMIN, List.of(ADMIN, "MANAGER", "EMPLOYEE"));

    private Roles() {
    }

    /** The role itself followed by every role it inherits from; an unknown role keeps only itself. */
    public static List<String> readableBy(String role) {
        return READABLE.getOrDefault(role, role == null ? List.of() : List.of(role));
    }

    /** Whether an account with this role may read a document open to these roles ("*" means everyone). */
    public static boolean mayRead(String role, List<String> allowedRoles) {
        if (ADMIN.equals(role) || allowedRoles.contains("*")) {
            return true;
        }
        return readableBy(role).stream().anyMatch(allowedRoles::contains);
    }
}
