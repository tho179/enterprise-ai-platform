package com.tho.enterpriseai.security;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.io.Decoders;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.time.Instant;
import java.util.Date;
import java.util.UUID;

/**
 * Signs and verifies the access token. identity-service signs it at sign-in; every
 * other service only verifies it and reads who is calling from its claims
 * (ADR 0015): {@code sub} = e-mail, {@code uid}, {@code name}, {@code role}.
 */
@Service
public class JwtService {

    static final String CLAIM_USER_ID = "uid";
    static final String CLAIM_NAME = "name";
    static final String CLAIM_ROLE = "role";

    private final SecretKey signingKey;
    private final long expirationMs;

    public JwtService(
            @Value("${jwt.secret}") String secret,
            @Value("${jwt.expiration:3600000}") long expirationMs
    ) {
        this.signingKey = Keys.hmacShaKeyFor(Decoders.BASE64.decode(secret));
        this.expirationMs = expirationMs;
    }

    /** The signed-in account as carried by a token. */
    public record TokenClaims(UUID userId, String email, String fullName, String role, Instant issuedAt) {
    }

    public String generateToken(UUID userId, String email, String fullName, String role) {
        Date now = new Date();
        return Jwts.builder()
                .subject(email)
                .claim(CLAIM_USER_ID, userId == null ? null : userId.toString())
                .claim(CLAIM_NAME, fullName)
                .claim(CLAIM_ROLE, role)
                .issuedAt(now)
                .expiration(new Date(now.getTime() + expirationMs))
                .signWith(signingKey)
                .compact();
    }

    /**
     * Verifies signature and expiry.
     *
     * @throws JwtException when the token is forged, malformed or expired
     */
    public TokenClaims verify(String token) {
        Claims claims = Jwts.parser()
                .verifyWith(signingKey)
                .build()
                .parseSignedClaims(token)
                .getPayload();
        String userId = claims.get(CLAIM_USER_ID, String.class);
        String role = claims.get(CLAIM_ROLE, String.class);
        if (claims.getSubject() == null || role == null) {
            throw new JwtException("Token without subject or role");
        }
        String name = claims.get(CLAIM_NAME, String.class);
        return new TokenClaims(
                userId == null ? null : UUID.fromString(userId),
                claims.getSubject(),
                name == null ? claims.getSubject() : name,
                role,
                claims.getIssuedAt() == null ? null : claims.getIssuedAt().toInstant());
    }
}
