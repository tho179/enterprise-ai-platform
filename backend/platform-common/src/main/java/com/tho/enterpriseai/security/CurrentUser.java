package com.tho.enterpriseai.security;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

import java.util.UUID;

/** The calling account, read from the verified token (JwtAuthenticationFilter). */
@Component
public class CurrentUser {

    public String email() {
        return authentication().getName();
    }

    /** The role without Spring's ROLE_ prefix, e.g. "ADMIN". */
    public String role() {
        return authentication().getAuthorities().stream()
                .map(authority -> authority.getAuthority().replaceFirst("^ROLE_", ""))
                .findFirst()
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.FORBIDDEN, "Tài khoản chưa có vai trò."));
    }

    public String fullName() {
        return principal().fullName();
    }

    public UUID id() {
        return principal().userId();
    }

    private TokenPrincipal principal() {
        if (authentication().getPrincipal() instanceof TokenPrincipal principal) {
            return principal;
        }
        throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Vui lòng đăng nhập.");
    }

    private static Authentication authentication() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication == null || !authentication.isAuthenticated()) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Vui lòng đăng nhập.");
        }
        return authentication;
    }
}
