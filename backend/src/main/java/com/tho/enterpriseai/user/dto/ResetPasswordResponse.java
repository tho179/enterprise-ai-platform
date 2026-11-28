package com.tho.enterpriseai.user.dto;

/** The temporary password, shown once to the administrator; it is stored only as a hash. */
public record ResetPasswordResponse(String temporaryPassword) {
}
