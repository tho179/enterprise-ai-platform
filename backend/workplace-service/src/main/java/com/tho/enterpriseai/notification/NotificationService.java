package com.tho.enterpriseai.notification;

import com.tho.enterpriseai.config.ApiException;
import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.ManagerRules;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.Clock;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

/** In-app notifications raised by the leave and ticket workflows. */
@Service
public class NotificationService {

    private static final int LIST_LIMIT = 50;

    private final NotificationRepository repository;
    private final UserRepository userRepository;
    private final CurrentAccount currentAccount;
    private final NotificationSocket socket;
    private final Clock clock;

    public NotificationService(
            NotificationRepository repository,
            UserRepository userRepository,
            CurrentAccount currentAccount,
            NotificationSocket socket,
            Clock clock
    ) {
        this.repository = repository;
        this.userRepository = userRepository;
        this.currentAccount = currentAccount;
        this.socket = socket;
        this.clock = clock;
    }

    public void notifyUser(UUID userId, String title, String body, String href) {
        if (userId == null) {
            return;
        }
        NotificationEntity saved = repository.save(NotificationEntity.builder()
                .userId(userId)
                .title(title)
                .body(body.length() > 1000 ? body.substring(0, 1000) : body)
                .href(href)
                .read(false)
                .createdAt(LocalDateTime.now(clock))
                .build());
        NotificationDto dto = NotificationDto.from(saved);
        // Push only once the decision that raised it is committed: a request that
        // rolls back (e.g. two managers deciding at once) must not show a ghost.
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    socket.push(userId, dto);
                }
            });
        } else {
            socket.push(userId, dto);
        }
    }

    /** Every active account with this role, except the one that caused the event. */
    public void notifyRole(String role, UUID except, String title, String body, String href) {
        for (User user : userRepository.findByRole(role)) {
            if (user.isActive() && !user.getId().equals(except)) {
                notifyUser(user.getId(), title, body, href);
            }
        }
    }

    /**
     * The people who decide on this employee's requests: the direct manager when
     * one is set, active and still a MANAGER, otherwise the administrators. A
     * manager of another department never decides for someone outside their team.
     * LeaveService and ReportService apply the same rule, so whoever is notified
     * may also decide.
     */
    public List<User> approversOf(User employee) {
        if (employee.getManagerId() != null) {
            List<User> direct = userRepository.findById(employee.getManagerId())
                    .filter(ManagerRules::isEffectiveManager)
                    .map(List::of)
                    .orElse(List.of());
            if (!direct.isEmpty()) {
                return direct;
            }
        }
        return userRepository.findByRole("ADMIN").stream()
                .filter(user -> user.isActive() && !user.getId().equals(employee.getId()))
                .toList();
    }

    public List<NotificationDto> mine() {
        UUID userId = currentAccount.user().getId();
        return repository.findByUserIdOrderByCreatedAtDesc(userId, PageRequest.of(0, LIST_LIMIT)).stream()
                .map(NotificationDto::from)
                .toList();
    }

    @Transactional
    public void markRead(UUID id) {
        NotificationEntity notification = repository.findByIdAndUserId(id, currentAccount.user().getId())
                .orElseThrow(() -> ApiException.notFound("Không tìm thấy thông báo."));
        notification.setRead(true);
    }

    @Transactional
    public void markAllRead() {
        repository.markAllRead(currentAccount.user().getId());
    }
}
