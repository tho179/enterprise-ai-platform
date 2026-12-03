package com.tho.enterpriseai.reset;

import com.tho.enterpriseai.user.CurrentAccount;
import jakarta.validation.constraints.Size;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Pending "Quên mật khẩu" requests for the administrators (ADMIN by SecurityConfig:
 * everything under /api/users). A request is answered with the existing
 * POST /api/users/{id}/reset-password, which closes it, or rejected here.
 */
@RestController
@RequestMapping("/api/users/password-reset-requests")
public class PasswordResetController {

    private final PasswordResetService service;
    private final CurrentAccount currentAccount;

    public PasswordResetController(PasswordResetService service, CurrentAccount currentAccount) {
        this.service = service;
        this.currentAccount = currentAccount;
    }

    public record RejectRequest(@Size(max = 500) String reason) {
    }

    @GetMapping
    public List<PasswordResetService.PendingRequest> pending() {
        return service.pending();
    }

    @PostMapping("/{id}/reject")
    public ResponseEntity<Void> reject(@PathVariable UUID id, @RequestBody(required = false) RejectRequest body) {
        service.reject(id, body == null ? null : body.reason(), currentAccount.user().getFullName());
        return ResponseEntity.noContent().build();
    }
}
