package com.tho.enterpriseai.user;

import java.util.Map;
import java.util.UUID;

/**
 * Who stands behind an employee's {@code managerId}. A direct manager counts only
 * while the account is active and still has the MANAGER role; a locked or demoted
 * manager is treated as no manager, so the employee's requests fall back to every
 * manager instead of waiting for someone who can no longer decide.
 *
 * NotificationService (who is told), LeaveService (who may decide) and
 * ReportService (whose figures a manager sees) all use this one rule.
 */
public final class ManagerRules {

    private ManagerRules() {
    }

    public static boolean isEffectiveManager(User manager) {
        return manager != null && manager.isActive() && "MANAGER".equals(manager.getRole());
    }

    /** True when the employee has a direct manager who can still decide; users are looked up in {@code usersById}. */
    public static boolean hasEffectiveManager(User employee, Map<UUID, User> usersById) {
        return employee.getManagerId() != null && isEffectiveManager(usersById.get(employee.getManagerId()));
    }
}
