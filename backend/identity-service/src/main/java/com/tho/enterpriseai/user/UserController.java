package com.tho.enterpriseai.user;

import com.tho.enterpriseai.user.dto.CreateUserRequest;
import com.tho.enterpriseai.user.dto.ResetPasswordResponse;
import com.tho.enterpriseai.user.dto.UpdateUserRequest;
import com.tho.enterpriseai.user.dto.UpdateManagerRequest;
import com.tho.enterpriseai.user.dto.UpdateRoleRequest;
import com.tho.enterpriseai.user.dto.UpdateStatusRequest;
import com.tho.enterpriseai.user.dto.UserResponse;
import jakarta.validation.Valid;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@RestController
@RequestMapping("/api/users")
public class UserController {

    private final UserService userService;
    private final com.tho.enterpriseai.reset.PasswordResetService passwordResets;
    private final CurrentAccount currentAccount;

    public UserController(UserService userService, com.tho.enterpriseai.reset.PasswordResetService passwordResets,
                          CurrentAccount currentAccount) {
        this.userService = userService;
        this.passwordResets = passwordResets;
        this.currentAccount = currentAccount;
    }

    @GetMapping
    public ResponseEntity<Page<UserResponse>> getAllUsers(
            @PageableDefault(size = 20, sort = "createdAt", direction = Sort.Direction.DESC) Pageable pageable
    ) {
        return ResponseEntity.ok(userService.getAllUsers(pageable));
    }

    @PostMapping
    public ResponseEntity<UserResponse> createUser(@Valid @RequestBody CreateUserRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(userService.createUser(request));
    }

    @PatchMapping("/{id}")
    public ResponseEntity<UserResponse> updateDetails(
            @PathVariable UUID id,
            @Valid @RequestBody UpdateUserRequest request
    ) {
        return ResponseEntity.ok(userService.updateDetails(id, request));
    }

    @PostMapping("/{id}/reset-password")
    public ResponseEntity<ResetPasswordResponse> resetPassword(@PathVariable UUID id) {
        ResetPasswordResponse response = userService.resetPassword(id);
        // a "Quên mật khẩu" request of this person is answered by this reset
        passwordResets.closeFor(id, currentAccount.user().getFullName());
        return ResponseEntity.ok(response);
    }

    @PatchMapping("/{id}/role")
    public ResponseEntity<UserResponse> updateRole(
            @PathVariable UUID id,
            @Valid @RequestBody UpdateRoleRequest request
    ) {
        return ResponseEntity.ok(userService.updateRole(id, request.getRole()));
    }

    public record UpdateEmailRequest(@jakarta.validation.constraints.NotBlank(message = "Vui lòng nhập email.")
                                     @jakarta.validation.constraints.Email(message = "Email không hợp lệ.") String email) {
    }

    @PatchMapping("/{id}/email")
    public ResponseEntity<UserResponse> updateEmail(@PathVariable UUID id,
                                                    @jakarta.validation.Valid @RequestBody UpdateEmailRequest request) {
        return ResponseEntity.ok(userService.updateEmail(id, request.email()));
    }

    @PatchMapping("/{id}/manager")
    public ResponseEntity<UserResponse> updateManager(
            @PathVariable UUID id,
            @RequestBody UpdateManagerRequest request
    ) {
        return ResponseEntity.ok(userService.setManager(id, request.managerId()));
    }

    @PatchMapping("/{id}/status")
    public ResponseEntity<UserResponse> updateStatus(
            @PathVariable UUID id,
            @RequestBody UpdateStatusRequest request
    ) {
        return ResponseEntity.ok(userService.setActive(id, Boolean.TRUE.equals(request.getActive())));
    }
}
