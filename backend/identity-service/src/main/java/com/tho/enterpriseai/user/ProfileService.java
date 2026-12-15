package com.tho.enterpriseai.user;

import com.tho.enterpriseai.auth.dto.AuthResponse;
import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.user.dto.ChangePasswordRequest;
import com.tho.enterpriseai.user.dto.ProfileResponse;
import com.tho.enterpriseai.user.dto.UpdateProfileRequest;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;

/** The signed-in person's own account: view it, edit the phone, change the password. */
@Service
public class ProfileService {

    private final CurrentAccount currentAccount;
    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public ProfileService(CurrentAccount currentAccount, UserRepository userRepository,
                          PasswordEncoder passwordEncoder, JwtService jwtService) {
        this.currentAccount = currentAccount;
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    public ProfileResponse me() {
        return toProfile(currentAccount.user());
    }

    public ProfileResponse update(UpdateProfileRequest request) {
        User user = currentAccount.user();
        user.setPhone(UserService.blankToNull(request.phone()));
        user.setUpdatedAt(LocalDateTime.now());
        return toProfile(userRepository.save(user));
    }

    /**
     * Checks the current password, applies the policy, and returns a fresh token:
     * tokens issued before the change stop working (JwtAuthenticationFilter).
     */
    public AuthResponse changePassword(ChangePasswordRequest request) {
        User user = currentAccount.user();
        if (!passwordEncoder.matches(request.currentPassword(), user.getPassword())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Mật khẩu hiện tại không đúng.");
        }
        PasswordPolicy.check(request.newPassword());
        if (passwordEncoder.matches(request.newPassword(), user.getPassword())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Mật khẩu mới phải khác mật khẩu hiện tại.");
        }
        LocalDateTime now = LocalDateTime.now();
        user.setPassword(passwordEncoder.encode(request.newPassword()));
        user.setMustChangePassword(false);
        user.setPasswordChangedAt(now);
        user.setUpdatedAt(now);
        User saved = userRepository.save(user);
        String token = jwtService.generateToken(saved.getId(), saved.getEmail(), saved.getFullName(), saved.getRole());
        return AuthResponse.of(saved, token);
    }

    private ProfileResponse toProfile(User user) {
        String managerName = user.getManagerId() == null ? null
                : userRepository.findById(user.getManagerId()).map(User::getFullName).orElse(null);
        return new ProfileResponse(user.getId(), user.getFullName(), user.getEmail(), user.getRole(),
                user.getPosition(), user.departmentName(), user.getPhone(), managerName,
                user.getCreatedAt(), user.getPasswordChangedAt(), user.isMustChangePassword());
    }
}
