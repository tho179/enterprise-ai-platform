package com.tho.enterpriseai.user;

import com.tho.enterpriseai.auth.dto.AuthResponse;
import com.tho.enterpriseai.user.dto.ChangePasswordRequest;
import com.tho.enterpriseai.user.dto.ProfileResponse;
import com.tho.enterpriseai.user.dto.UpdateProfileRequest;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Any signed-in account, about itself. Reachable also while a password change is pending. */
@RestController
@RequestMapping("/api/me")
public class MeController {

    private final ProfileService profileService;

    public MeController(ProfileService profileService) {
        this.profileService = profileService;
    }

    @GetMapping
    public ResponseEntity<ProfileResponse> me() {
        return ResponseEntity.ok(profileService.me());
    }

    @PatchMapping
    public ResponseEntity<ProfileResponse> update(@Valid @RequestBody UpdateProfileRequest request) {
        return ResponseEntity.ok(profileService.update(request));
    }

    @PatchMapping("/password")
    public ResponseEntity<AuthResponse> changePassword(@Valid @RequestBody ChangePasswordRequest request) {
        return ResponseEntity.ok(profileService.changePassword(request));
    }
}
