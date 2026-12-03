package com.tho.enterpriseai.auth;

import com.tho.enterpriseai.auth.dto.AuthResponse;
import com.tho.enterpriseai.auth.dto.LoginRequest;
import com.tho.enterpriseai.auth.dto.RegisterRequest;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;

    private final com.tho.enterpriseai.reset.PasswordResetService passwordResets;

    public AuthController(AuthService authService, com.tho.enterpriseai.reset.PasswordResetService passwordResets) {
        this.passwordResets = passwordResets;
        this.authService = authService;
    }

    @PostMapping("/register")
    public ResponseEntity<AuthResponse> register(@Valid @RequestBody RegisterRequest request){
        return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(authService.register(request));
    }

    /**
     * "Quên mật khẩu": always 202 with the same text, whether or not the address has an
     * account (PasswordResetService.request).
     */
    @PostMapping("/forgot-password")
    public ResponseEntity<java.util.Map<String, String>> forgotPassword(
            @Valid @RequestBody com.tho.enterpriseai.reset.ForgotPasswordRequest request) {
        passwordResets.request(request.email(), request.note());
        return ResponseEntity.accepted().body(java.util.Map.of("message",
                "Nếu email thuộc một tài khoản đang hoạt động, quản trị viên sẽ liên hệ để xác minh và cấp mật khẩu tạm."));
    }

    @PostMapping("/login")
    public ResponseEntity<AuthResponse> login(@Valid @RequestBody LoginRequest request){
        return ResponseEntity.ok(authService.login(request));
    }
}
