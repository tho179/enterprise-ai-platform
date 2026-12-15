package com.tho.enterpriseai.user.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.UUID;

/** What an administrator edits on an account (name and HR details; role and status have their own calls). */
public record UpdateUserRequest(
        @NotBlank(message = "Họ tên không được để trống.") @Size(max = 120) String fullName,
        @Size(max = 120) String position,
        UUID departmentId,
        @Size(max = 30) String phone) {
}
