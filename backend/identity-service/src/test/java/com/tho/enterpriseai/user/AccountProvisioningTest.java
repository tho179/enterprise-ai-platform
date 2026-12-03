package com.tho.enterpriseai.user;

import com.tho.enterpriseai.auth.AuthService;
import com.tho.enterpriseai.auth.dto.AuthResponse;
import com.tho.enterpriseai.auth.dto.RegisterRequest;
import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.user.dto.ChangePasswordRequest;
import com.tho.enterpriseai.user.dto.CreateUserRequest;
import com.tho.enterpriseai.user.dto.ResetPasswordResponse;
import com.tho.enterpriseai.user.dto.UpdateProfileRequest;
import com.tho.enterpriseai.user.dto.UpdateUserRequest;
import com.tho.enterpriseai.user.dto.UserResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.server.ResponseStatusException;

import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** ADR 0012: accounts come from the administrator, and the person then owns the password. */
class AccountProvisioningTest {

    private final UserRepository repository = mock(UserRepository.class);
    private final PasswordEncoder encoder = new BCryptPasswordEncoder(4);
    private final JwtService jwt = mock(JwtService.class);
    private final CurrentAccount currentUser = mock(CurrentAccount.class);
    private final UserService users = new UserService(repository, encoder, mock(com.tho.enterpriseai.messaging.EventPublisher.class), new EmailPolicy("congty.vn"));
    private final ProfileService profile = new ProfileService(currentUser, repository, encoder, jwt);
    private User account;

    @BeforeEach
    void setUp() {
        account = User.builder().id(UUID.randomUUID()).fullName("Nguyễn Văn A").email("nva@congty.vn")
                .role("EMPLOYEE").active(true).password(encoder.encode("Tam12345")).mustChangePassword(true).build();
        when(repository.save(any())).thenAnswer(call -> call.getArgument(0));
        when(repository.findById(account.getId())).thenReturn(Optional.of(account));
        when(currentUser.user()).thenReturn(account);
        when(jwt.generateToken(any(), anyString(), anyString(), anyString())).thenReturn("new-token");
    }

    @Test
    void selfRegistrationIsOffByDefault() {
        AuthService auth = new AuthService(repository, encoder, jwt, false);
        RegisterRequest request = new RegisterRequest();
        request.setFullName("Người lạ");
        request.setEmail("la@ngoai.vn");
        request.setPassword("Matkhau123");
        ResponseStatusException error = assertThrows(ResponseStatusException.class, () -> auth.register(request));
        assertEquals(HttpStatus.FORBIDDEN, error.getStatusCode());
        verify(repository, never()).save(any());
    }

    @Test
    void anAccountTheAdminCreatesMustChangeItsPassword() {
        CreateUserRequest request = new CreateUserRequest();
        request.setFullName("Lê Văn D");
        request.setEmail("LVD@congty.vn ");
        request.setPassword("Tam12345");
        request.setRole("employee");
        request.setPosition("Chuyên viên");
        request.setDepartment(" ");
        UserResponse created = users.createUser(request);
        assertTrue(created.isMustChangePassword());
        assertEquals("lvd@congty.vn", created.getEmail());
        assertEquals("Chuyên viên", created.getPosition());
        assertEquals(null, created.getDepartment());
    }

    @Test
    void aWeakPasswordIsRefusedWhenCreatingAnAccount() {
        CreateUserRequest request = new CreateUserRequest();
        request.setFullName("Lê Văn D");
        request.setEmail("lvd@congty.vn");
        request.setPassword("chicochu");
        request.setRole("EMPLOYEE");
        assertThrows(ResponseStatusException.class, () -> users.createUser(request));
    }

    @Test
    void theAdminEditsNameAndHrDetails() {
        UserResponse updated = users.updateDetails(account.getId(),
                new UpdateUserRequest("Nguyễn Văn An", "Trưởng nhóm", "Phòng Kinh doanh", ""));
        assertEquals("Nguyễn Văn An", updated.getFullName());
        assertEquals("Trưởng nhóm", updated.getPosition());
        assertEquals("Phòng Kinh doanh", updated.getDepartment());
        assertEquals(null, updated.getPhone());
    }

    @Test
    void aResetGivesAWorkingTemporaryPasswordAndEndsOldSessions() {
        account.setMustChangePassword(false);
        ResetPasswordResponse reset = users.resetPassword(account.getId());
        assertTrue(encoder.matches(reset.temporaryPassword(), account.getPassword()));
        assertTrue(account.isMustChangePassword());
        assertNotNull(account.getPasswordChangedAt());
        PasswordPolicy.check(reset.temporaryPassword());
    }

    @Test
    void temporaryPasswordsAlwaysPassThePolicy() {
        for (int i = 0; i < 500; i++) {
            PasswordPolicy.check(PasswordPolicy.temporary());
        }
    }

    @Test
    void thePolicyRefusesShortOrLetterOnlyPasswords() {
        assertThrows(ResponseStatusException.class, () -> PasswordPolicy.check("Ab1"));
        assertThrows(ResponseStatusException.class, () -> PasswordPolicy.check("chicochuthoi"));
        assertThrows(ResponseStatusException.class, () -> PasswordPolicy.check("1234567890"));
        assertThrows(ResponseStatusException.class, () -> PasswordPolicy.check(" Matkhau123"));
        PasswordPolicy.check("Matkhau123");
    }

    @Test
    void changingThePasswordNeedsTheCurrentOneAndANewOne() {
        assertThrows(ResponseStatusException.class,
                () -> profile.changePassword(new ChangePasswordRequest("SaiMatKhau1", "Moi123456")));
        assertThrows(ResponseStatusException.class,
                () -> profile.changePassword(new ChangePasswordRequest("Tam12345", "Tam12345")));
        assertThrows(ResponseStatusException.class,
                () -> profile.changePassword(new ChangePasswordRequest("Tam12345", "ngan1")));
        assertTrue(account.isMustChangePassword());
    }

    @Test
    void aSuccessfulChangeClearsTheFlagAndReturnsAFreshToken() {
        AuthResponse response = profile.changePassword(new ChangePasswordRequest("Tam12345", "Moi123456"));
        assertEquals("new-token", response.getAccessToken());
        assertFalse(response.isMustChangePassword());
        assertFalse(account.isMustChangePassword());
        assertNotNull(account.getPasswordChangedAt());
        assertTrue(encoder.matches("Moi123456", account.getPassword()));
    }

    @Test
    void theUserEditsOnlyThePhone() {
        account.setPosition("Chuyên viên");
        var me = profile.update(new UpdateProfileRequest("0912 345 678"));
        assertEquals("0912 345 678", me.phone());
        assertEquals("Chuyên viên", me.position());
        assertEquals("Nguyễn Văn A", me.fullName());
    }
}
