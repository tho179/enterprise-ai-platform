package com.tho.enterpriseai.user;

import com.tho.enterpriseai.security.CurrentUser;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

/**
 * The signed-in account from the copy. An account created a moment ago may not
 * have reached the copy yet; it is then fetched from identity-service once.
 */
@Component
public class CurrentAccount {

    private final CurrentUser currentUser;
    private final UserRepository userRepository;
    private final UserDirectorySync directory;

    public CurrentAccount(CurrentUser currentUser, UserRepository userRepository, UserDirectorySync directory) {
        this.currentUser = currentUser;
        this.userRepository = userRepository;
        this.directory = directory;
    }

    public User user() {
        String email = currentUser.email();
        return userRepository.findByEmail(email)
                .or(() -> directory.fetch(email))
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Vui lòng đăng nhập."));
    }
}
