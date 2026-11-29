package com.tho.enterpriseai.user;

import com.tho.enterpriseai.security.JwtService;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;

import java.time.LocalDateTime;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

/**
 * The account checks the gateway asks for on every request: the same rules the
 * monolith's filter applied, now in one place for every service (ADR 0012, 0015).
 */
class AccountCheckControllerTest {

    private static final String SECRET = "dGVzdC1vbmx5LXNlY3JldC10ZXN0LW9ubHktc2VjcmV0LXRlc3Qtb25seS1zZWNyZXQtMDAwMA==";

    private final JwtService jwt = new JwtService(SECRET, 3_600_000);
    private final UserRepository users = mock(UserRepository.class);
    private final AccountCheckController check = new AccountCheckController(jwt, users);

    private User account(String email, String role) {
        User user = User.builder().id(UUID.randomUUID()).email(email).fullName("A").role(role).active(true)
                .createdAt(LocalDateTime.now()).build();
        when(users.findByEmail(email)).thenReturn(Optional.of(user));
        return user;
    }

    private String tokenFor(User user) {
        return jwt.generateToken(user.getId(), user.getEmail(), user.getFullName(), user.getRole());
    }

    private HttpStatus status(String token, String path) {
        ResponseEntity<Map<String, Object>> answer = check.check(token, path);
        return HttpStatus.valueOf(answer.getStatusCode().value());
    }

    @Test
    void anActiveAccountPasses() {
        User user = account("nva@congty.vn", "EMPLOYEE");
        assertEquals(HttpStatus.NO_CONTENT, status(tokenFor(user), "/api/documents"));
    }

    @Test
    void noTokenAForgedOneOrAnUnknownAccountIs401() {
        assertEquals(HttpStatus.UNAUTHORIZED, status(null, "/api/documents"));
        assertEquals(HttpStatus.UNAUTHORIZED, status("not-a-token", "/api/documents"));
        String ghost = jwt.generateToken(UUID.randomUUID(), "ghost@congty.vn", "G", "ADMIN");
        assertEquals(HttpStatus.UNAUTHORIZED, status(ghost, "/api/documents"));
    }

    @Test
    void aLockedAccountIs401EvenWithAValidToken() {
        User user = account("locked@congty.vn", "ADMIN");
        String token = tokenFor(user);
        user.setActive(false);
        assertEquals(HttpStatus.UNAUTHORIZED, status(token, "/api/documents"));
    }

    @Test
    void aRoleChangeEndsTheTokenSoTheNewRoleComesWithTheNextSignIn() {
        User user = account("demoted@congty.vn", "ADMIN");
        String token = tokenFor(user);
        user.setRole("EMPLOYEE");
        assertEquals(HttpStatus.UNAUTHORIZED, status(token, "/api/users"));
    }

    @Test
    void aTokenIssuedBeforeThePasswordChangeIs401() {
        User user = account("changed@congty.vn", "EMPLOYEE");
        String token = tokenFor(user);
        user.setPasswordChangedAt(LocalDateTime.now().plusSeconds(5));
        assertEquals(HttpStatus.UNAUTHORIZED, status(token, "/api/me"));
    }

    @Test
    void anAdminSetPasswordMustBeReplacedBeforeAnythingElse() {
        User user = account("pending@congty.vn", "EMPLOYEE");
        user.setMustChangePassword(true);
        String token = tokenFor(user);
        assertEquals(HttpStatus.FORBIDDEN, status(token, "/api/documents"));
        assertEquals(HttpStatus.FORBIDDEN, status(token, "/api/ai/chat"));
        assertEquals(HttpStatus.NO_CONTENT, status(token, "/api/me"));
        assertEquals(HttpStatus.NO_CONTENT, status(token, "/api/me/password"));
    }

    @Test
    void aTokenFromBeforeTheSplitWithoutAUserIdMustBeRenewed() {
        account("old@congty.vn", "EMPLOYEE");
        String old = jwt.generateToken(null, "old@congty.vn", "A", "EMPLOYEE");
        assertEquals(HttpStatus.UNAUTHORIZED, status(old, "/api/documents"));
    }
}
