package com.tho.enterpriseai.user.dto;

import jakarta.validation.constraints.Pattern;

/** The user edits only the phone; name, position and department are HR data kept by the administrator. */
public record UpdateProfileRequest(
        @Pattern(regexp = "^$|^[0-9+ ().-]{6,30}$", message = "Số điện thoại không hợp lệ.") String phone) {
}
