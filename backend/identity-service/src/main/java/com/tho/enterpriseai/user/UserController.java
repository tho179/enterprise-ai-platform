package com.tho.enterpriseai.user;

import com.tho.enterpriseai.user.dto.CreateUserRequest;
import com.tho.enterpriseai.user.dto.ResetPasswordResponse;
import com.tho.enterpriseai.user.dto.UpdateUserRequest;
import com.tho.enterpriseai.user.dto.UpdateManagerRequest;
import com.tho.enterpriseai.user.dto.UpdateRoleRequest;
import com.tho.enterpriseai.user.dto.UpdateStatusRequest;
import com.tho.enterpriseai.user.dto.UserResponse;
import com.tho.enterpriseai.config.PageResponse;
import jakarta.validation.Valid;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/users")
public class UserController {

    private final UserService userService;
    private final com.tho.enterpriseai.reset.PasswordResetService passwordResets;
    private final CurrentAccount currentAccount;
    private final EmployeeImportService employeeImport;

    public UserController(UserService userService, com.tho.enterpriseai.reset.PasswordResetService passwordResets,
                          CurrentAccount currentAccount, EmployeeImportService employeeImport) {
        this.employeeImport = employeeImport;
        this.userService = userService;
        this.passwordResets = passwordResets;
        this.currentAccount = currentAccount;
    }

    /** One page of accounts; q looks in the name, e-mail, position and department. */
    @GetMapping
    public PageResponse<UserResponse> search(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) String role,
            @RequestParam(required = false) UUID departmentId,
            @RequestParam(required = false) Boolean active,
            @PageableDefault(size = 20, sort = "createdAt", direction = Sort.Direction.DESC) Pageable pageable
    ) {
        return userService.search(q, role, departmentId, active, pageable);
    }

    @GetMapping("/counts")
    public UserService.Counts counts() {
        return userService.counts();
    }

    /** Active managers, to choose a direct manager or a department head from. */
    @GetMapping("/managers")
    public List<UserService.ManagerOption> managers() {
        return userService.managers();
    }

    /**
     * Creates accounts from an Excel file. Without commit the rows are only checked;
     * with it they are created, all or none, each with a temporary password shown once.
     */
    @PostMapping("/import")
    public EmployeeImportService.Result importEmployees(@RequestParam("file") MultipartFile file,
                                                        @RequestParam(defaultValue = "false") boolean commit) {
        return employeeImport.run(file, commit);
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
