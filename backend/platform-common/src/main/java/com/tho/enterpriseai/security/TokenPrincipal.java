package com.tho.enterpriseai.security;

import java.security.Principal;
import java.util.UUID;

/** Who is calling, as the verified token says; {@link #getName()} is the e-mail. */
public record TokenPrincipal(UUID userId, String email, String fullName, String role) implements Principal {

    @Override
    public String getName() {
        return email;
    }
}
