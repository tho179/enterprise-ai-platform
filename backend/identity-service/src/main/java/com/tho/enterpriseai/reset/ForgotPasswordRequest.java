package com.tho.enterpriseai.reset;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** Sent from the sign-in page; the note may say how to reach the person. */
public record ForgotPasswordRequest(
        @NotBlank(message = "Vui lòng nhập email.") @Email(message = "Email không hợp lệ.") @Size(max = 255) String email,
        @Size(max = 500, message = "Lời nhắn tối đa 500 ký tự.") String note
) {
}
