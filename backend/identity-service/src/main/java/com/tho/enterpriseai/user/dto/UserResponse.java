package com.tho.enterpriseai.user.dto;

import lombok.AllArgsConstructor;
import lombok.Getter;

import java.time.LocalDateTime;
import java.util.UUID;

@Getter
@AllArgsConstructor
public class UserResponse {
    private UUID id;
    private String fullName;
    private String email;
    private String role;
    private boolean active;
    private LocalDateTime createdAt;
    private UUID managerId;
    private String managerName;
    private String position;
    private UUID departmentId;
    private String department;
    private String phone;
    /** The account still has the password an administrator set. */
    private boolean mustChangePassword;
}
