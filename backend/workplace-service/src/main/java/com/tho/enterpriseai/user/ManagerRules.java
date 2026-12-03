package com.tho.enterpriseai.user;

/**
 * Who stands behind an employee's {@code managerId}. A direct manager counts only
 * while the account is active and still has the MANAGER role; a locked or demoted
 * manager is treated as no manager, so the employee's requests go to the
 * administrators instead of waiting for someone who can no longer decide.
 *
 * NotificationService.approversOf (who is told) uses this rule; LeaveService and
 * ReportService only let the direct manager or an administrator decide and see.
 */
public final class ManagerRules {

    private ManagerRules() {
    }

    public static boolean isEffectiveManager(User manager) {
        return manager != null && manager.isActive() && "MANAGER".equals(manager.getRole());
    }
}
