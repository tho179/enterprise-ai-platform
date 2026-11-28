package com.tho.enterpriseai.user.dto;

import java.time.LocalDateTime;
import java.util.UUID;

/** The signed-in person's own account. */
public record ProfileResponse(
        UUID id,
        String fullName,
        String email,
        String role,
        String position,
        String department,
        String phone,
        String managerName,
        LocalDateTime createdAt,
        LocalDateTime passwordChangedAt,
        boolean mustChangePassword) {
}
