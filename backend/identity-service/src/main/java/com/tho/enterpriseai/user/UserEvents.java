package com.tho.enterpriseai.user;

import com.tho.enterpriseai.messaging.Events;

/** An account as the other services see it: everything but the password hash. */
public final class UserEvents {

    private UserEvents() {
    }

    public static Events.UserUpserted upserted(User user) {
        return new Events.UserUpserted(
                user.getId(),
                user.getFullName(),
                user.getEmail(),
                user.getRole(),
                user.isActive(),
                user.getManagerId(),
                user.getPosition(),
                user.departmentName(),
                user.getPhone(),
                user.isMustChangePassword(),
                user.getPasswordChangedAt(),
                user.getCreatedAt(),
                user.getUpdatedAt(),
                user.getDepartment() == null ? null : user.getDepartment().getId(),
                user.getDepartment() == null ? null : user.getDepartment().getHeadId());
    }
}
