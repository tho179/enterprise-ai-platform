package com.tho.enterpriseai.reset;

import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.time.Clock;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * "Quên mật khẩu" (ADR 0012, amendment 2026-12-03). Accounts are given by the
 * administrators, so a forgotten password goes back to them: the person sends a
 * request from the sign-in page, an administrator checks who it is outside the
 * system (the phone on file, in person) and gives a temporary password with the
 * existing reset, which closes the request. No e-mail is sent and nothing on the
 * page tells whether an address has an account.
 */
@Service
public class PasswordResetService {

    private static final Logger logger = LoggerFactory.getLogger(PasswordResetService.class);
    /** Requests per account per hour; more are dropped silently. */
    static final int HOURLY_LIMIT = 3;
    private static final int NOTE_MAX = 500;

    private final PasswordResetRequestRepository requests;
    private final UserRepository users;
    private final EventPublisher events;
    private final Clock clock;

    public PasswordResetService(PasswordResetRequestRepository requests, UserRepository users,
                                EventPublisher events, Clock clock) {
        this.requests = requests;
        this.users = users;
        this.events = events;
        this.clock = clock;
    }

    /** A pending request as the administrators see it. */
    public record PendingRequest(UUID id, UUID userId, String fullName, String email, String department,
                                 String phone, String note, LocalDateTime requestedAt) {
    }

    /**
     * Records a request for an active account and tells the administrators. Unknown,
     * locked or too frequent addresses are ignored without a sign, so the caller always
     * gets the same answer.
     */
    @Transactional
    public void request(String email, String note) {
        String address = email == null ? "" : email.trim();
        Optional<User> found = users.findByEmailIgnoreCase(address);
        if (found.isEmpty() || !Boolean.TRUE.equals(found.get().getActive())) {
            logger.info("Password reset asked for an unknown or locked account");
            return;
        }
        User user = found.get();
        LocalDateTime now = LocalDateTime.now(clock);
        if (requests.countByUserIdAndRequestedAtAfter(user.getId(), now.minusHours(1)) >= HOURLY_LIMIT) {
            logger.info("Password reset requests for {} over the hourly limit", user.getId());
            return;
        }
        String cleanNote = clean(note);
        List<PasswordResetRequestEntity> open = requests.findByUserIdAndStatus(user.getId(),
                PasswordResetRequestEntity.PENDING);
        if (!open.isEmpty()) {
            // one open request per person: a second one only refreshes it
            PasswordResetRequestEntity existing = open.get(0);
            existing.setRequestedAt(now);
            if (cleanNote != null) existing.setNote(cleanNote);
            requests.save(existing);
            return;
        }
        requests.save(PasswordResetRequestEntity.builder()
                .id(UUID.randomUUID())
                .userId(user.getId())
                .note(cleanNote)
                .status(PasswordResetRequestEntity.PENDING)
                .requestedAt(now)
                .build());
        events.publish(Events.NOTIFICATION_REQUESTED, new Events.NotificationRequested(
                null, List.of("ADMIN"), "Yêu cầu đặt lại mật khẩu",
                user.getFullName() + " (" + user.getEmail() + ") quên mật khẩu. Xác minh người yêu cầu rồi đặt lại mật khẩu.",
                "/users"));
    }

    @Transactional(readOnly = true)
    public List<PendingRequest> pending() {
        List<PasswordResetRequestEntity> open = requests.findByStatusOrderByRequestedAtAsc(PasswordResetRequestEntity.PENDING);
        Map<UUID, User> byId = users.findAllById(open.stream().map(PasswordResetRequestEntity::getUserId).toList())
                .stream().collect(Collectors.toMap(User::getId, Function.identity()));
        return open.stream()
                .filter(request -> byId.containsKey(request.getUserId()))
                .map(request -> {
                    User user = byId.get(request.getUserId());
                    return new PendingRequest(request.getId(), user.getId(), user.getFullName(), user.getEmail(),
                            user.departmentName(), user.getPhone(), request.getNote(), request.getRequestedAt());
                })
                .toList();
    }

    /** The administrator gave a temporary password (UserService.resetPassword): the request is done. */
    @Transactional
    public void closeFor(UUID userId, String administrator) {
        for (PasswordResetRequestEntity request : requests.findByUserIdAndStatus(userId, PasswordResetRequestEntity.PENDING)) {
            request.setStatus(PasswordResetRequestEntity.DONE);
            request.setHandledBy(administrator);
            request.setHandledAt(LocalDateTime.now(clock));
            requests.save(request);
        }
    }

    /** The person could not be verified, or did not send it: closed without a new password. */
    @Transactional
    public void reject(UUID id, String reason, String administrator) {
        PasswordResetRequestEntity request = requests.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Không tìm thấy yêu cầu."));
        if (!PasswordResetRequestEntity.PENDING.equals(request.getStatus())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Yêu cầu đã được xử lý.");
        }
        request.setStatus(PasswordResetRequestEntity.REJECTED);
        request.setHandledBy(administrator);
        request.setHandledAt(LocalDateTime.now(clock));
        request.setResolutionNote(clean(reason));
        requests.save(request);
    }

    private static String clean(String text) {
        if (text == null || text.isBlank()) return null;
        String trimmed = text.strip();
        return trimmed.length() > NOTE_MAX ? trimmed.substring(0, NOTE_MAX) : trimmed;
    }
}
