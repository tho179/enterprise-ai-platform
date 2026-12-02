package com.tho.enterpriseai.auth.dto;

import com.tho.enterpriseai.user.User;
import lombok.AllArgsConstructor;
import lombok.Getter;

import java.util.UUID;

@Getter
@AllArgsConstructor
public class AuthResponse {
    private UUID id;
    private String fullName;
    private String email;
    private String role;
    private String accessToken;
    /** The password was set by an administrator: the client asks for a new one first. */
    private boolean mustChangePassword;

    public static AuthResponse of(User user, String token) {
        return new AuthResponse(user.getId(), user.getFullName(), user.getEmail(), user.getRole(),
                token, user.isMustChangePassword());
    }
}
