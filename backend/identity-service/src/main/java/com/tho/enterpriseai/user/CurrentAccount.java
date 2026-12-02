package com.tho.enterpriseai.user;

import com.tho.enterpriseai.security.CurrentUser;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

/** The signed-in account's full record; 401 when the token's e-mail no longer exists. */
@Component
public class CurrentAccount {

    private final CurrentUser currentUser;
    private final UserRepository userRepository;

    public CurrentAccount(CurrentUser currentUser, UserRepository userRepository) {
        this.currentUser = currentUser;
        this.userRepository = userRepository;
    }

    public User user() {
        return userRepository.findByEmail(currentUser.email())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Vui lòng đăng nhập."));
    }
}
