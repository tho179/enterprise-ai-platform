package com.tho.enterpriseai.security;

import io.jsonwebtoken.JwtException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.List;

/**
 * Turns a bearer token into the request's principal, from the token alone.
 *
 * <p>The account checks that need the user record (locked, password changed
 * since the token was issued, role changed, password still to be replaced) are
 * made once per request by api-gateway through identity-service
 * ({@code /internal/auth/check}). Services sit behind the gateway and trust a
 * token whose signature and expiry they verify here (ADR 0015).
 */
@Component
public class JwtAuthenticationFilter extends OncePerRequestFilter {

    private final JwtService jwtService;

    public JwtAuthenticationFilter(JwtService jwtService) {
        this.jwtService = jwtService;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        String header = request.getHeader("Authorization");
        if (header == null || !header.startsWith("Bearer ")) {
            chain.doFilter(request, response);
            return;
        }
        JwtService.TokenClaims claims;
        try {
            claims = jwtService.verify(header.substring(7));
        } catch (JwtException | IllegalArgumentException invalid) {
            writeUnauthorized(response);
            return;
        }
        TokenPrincipal principal = new TokenPrincipal(claims.userId(), claims.email(), claims.fullName(), claims.role());
        SecurityContextHolder.getContext().setAuthentication(new UsernamePasswordAuthenticationToken(
                principal, null, List.of(new SimpleGrantedAuthority("ROLE_" + claims.role()))));
        chain.doFilter(request, response);
    }

    public static void writeUnauthorized(HttpServletResponse response) throws IOException {
        response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
        response.setContentType("application/json");
        response.setCharacterEncoding("UTF-8");
        response.getWriter().write("{\"status\":401,\"error\":\"Unauthorized\",\"message\":\"Invalid or expired token\"}");
    }
}
