package com.tho.enterpriseai.user;

import com.tho.enterpriseai.messaging.Events;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

/**
 * Every account, for services that keep a copy (workplace-service). They load it
 * at startup and then follow {@code user.upserted} events, so a copy that missed
 * events while its service was down catches up.
 */
@RestController
@RequestMapping("/internal/users")
public class UserDirectoryController {

    private final UserRepository userRepository;

    public UserDirectoryController(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    @GetMapping
    public List<Events.UserUpserted> all() {
        return userRepository.findAll().stream().map(UserEvents::upserted).toList();
    }

    @GetMapping("/by-email")
    public Events.UserUpserted byEmail(@RequestParam String email) {
        return userRepository.findByEmail(email).map(UserEvents::upserted)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy người dùng."));
    }
}
