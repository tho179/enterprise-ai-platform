package com.tho.enterpriseai.user;

import com.tho.enterpriseai.security.JwtService;
import io.jsonwebtoken.JwtException;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.ZoneId;
import java.util.Map;

/**
 * Asked by api-gateway before it forwards a request: may this token still be used
 * for this path? The token alone cannot say, since the account may have changed
 * after it was issued. Same rules as the monolith's filter (ADR 0012, 0015):
 * <ul>
 *   <li>401 when the account is gone or locked, the password changed after the
 *       token was issued, or the role changed (sign in again for the new role);</li>
 *   <li>403 PASSWORD_CHANGE_REQUIRED while an administrator-set password waits to
 *       be replaced, except on {@code /api/me} and {@code /api/auth}.</li>
 * </ul>
 */
@RestController
@RequestMapping("/internal/auth")
public class AccountCheckController {

    private static final Map<String, Object> UNAUTHORIZED =
            Map.of("status", 401, "error", "Unauthorized", "message", "Invalid or expired token");
    private static final Map<String, Object> PASSWORD_CHANGE_REQUIRED = Map.of(
            "status", 403, "code", "PASSWORD_CHANGE_REQUIRED", "message", "Bạn cần đổi mật khẩu trước khi tiếp tục.");

    private final JwtService jwtService;
    private final UserRepository userRepository;

    public AccountCheckController(JwtService jwtService, UserRepository userRepository) {
        this.jwtService = jwtService;
        this.userRepository = userRepository;
    }

    @GetMapping("/check")
    public ResponseEntity<Map<String, Object>> check(
            @RequestHeader(value = "X-Checked-Token", required = false) String token,
            @RequestHeader(value = "X-Original-Path", required = false) String path
    ) {
        if (token == null || token.isBlank()) {
            return reject(HttpStatus.UNAUTHORIZED, UNAUTHORIZED);
        }
        JwtService.TokenClaims claims;
        try {
            claims = jwtService.verify(token);
        } catch (JwtException | IllegalArgumentException invalid) {
            return reject(HttpStatus.UNAUTHORIZED, UNAUTHORIZED);
        }
        User user = userRepository.findByEmail(claims.email()).orElse(null);
        if (user == null || !user.isActive() || claims.userId() == null
                || !user.getId().equals(claims.userId())
                || !user.getRole().equals(claims.role())
                || issuedBeforePasswordChange(claims, user)) {
            return reject(HttpStatus.UNAUTHORIZED, UNAUTHORIZED);
        }
        if (user.isMustChangePassword() && !allowedBeforePasswordChange(path)) {
            return reject(HttpStatus.FORBIDDEN, PASSWORD_CHANGE_REQUIRED);
        }
        return ResponseEntity.noContent().build();
    }

    private static boolean issuedBeforePasswordChange(JwtService.TokenClaims claims, User user) {
        if (user.getPasswordChangedAt() == null || claims.issuedAt() == null) {
            return false;
        }
        // iat has second precision: compare whole seconds so the token issued with the change stays valid.
        long changed = user.getPasswordChangedAt().atZone(ZoneId.systemDefault()).toEpochSecond();
        return claims.issuedAt().getEpochSecond() < changed;
    }

    static boolean allowedBeforePasswordChange(String path) {
        return path != null && (path.equals("/api/me") || path.startsWith("/api/me/") || path.startsWith("/api/auth/"));
    }

    private static ResponseEntity<Map<String, Object>> reject(HttpStatus status, Map<String, Object> body) {
        return ResponseEntity.status(status).contentType(MediaType.APPLICATION_JSON).body(body);
    }
}
