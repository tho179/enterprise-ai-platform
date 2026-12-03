package com.tho.enterpriseai.notification;

import com.tho.enterpriseai.user.CurrentAccount;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class NotificationServiceTest {

    // 03:00 UTC is 10:00 in Hanoi.
    private final Clock clock = Clock.fixed(Instant.parse("2026-11-23T03:00:00Z"), ZoneId.of("Asia/Ho_Chi_Minh"));

    private final NotificationRepository repository = mock(NotificationRepository.class);
    private final UserRepository users = mock(UserRepository.class);
    private final NotificationSocket socket = mock(NotificationSocket.class);
    private final NotificationService service =
            new NotificationService(repository, users, mock(CurrentAccount.class), socket, clock);

    private final User manager = user("Trần Thu Hà", "MANAGER", null);
    private final User otherManager = user("Đỗ Minh K", "MANAGER", null);

    private static User user(String name, String role, UUID managerId) {
        return User.builder().id(UUID.randomUUID()).fullName(name).email(UUID.randomUUID() + "@congty.vn")
                .role(role).active(true).managerId(managerId).build();
    }

    @AfterEach
    void clearSynchronization() {
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.clearSynchronization();
        }
    }

    private void stubSave() {
        when(repository.save(any())).thenAnswer(call -> {
            NotificationEntity entity = call.getArgument(0);
            entity.setId(UUID.randomUUID());
            return entity;
        });
    }

    @Test
    void theActiveDirectManagerIsTheOnlyDecider() {
        User employee = user("Nguyễn Văn A", "EMPLOYEE", manager.getId());
        when(users.findById(manager.getId())).thenReturn(Optional.of(manager));

        assertEquals(List.of(manager), service.approversOf(employee));
    }

    @Test
    void aLockedDirectManagerFallsBackToTheAdministrators() {
        User locked = user("Bùi Văn D", "MANAGER", null);
        locked.setActive(false);
        User admin = user("Quản trị", "ADMIN", null);
        User lockedAdmin = user("Quản trị cũ", "ADMIN", null);
        lockedAdmin.setActive(false);
        User employee = user("Nguyễn Văn A", "EMPLOYEE", locked.getId());
        when(users.findById(locked.getId())).thenReturn(Optional.of(locked));
        when(users.findByRole("ADMIN")).thenReturn(List.of(admin, lockedAdmin));

        assertEquals(List.of(admin), service.approversOf(employee));
    }

    @Test
    void aDemotedDirectManagerFallsBackToTheAdministrators() {
        // Their role was changed to EMPLOYEE; managerId on the report still points at them.
        User demoted = user("Bùi Văn D", "EMPLOYEE", null);
        User admin = user("Quản trị", "ADMIN", null);
        User employee = user("Nguyễn Văn A", "EMPLOYEE", demoted.getId());
        when(users.findById(demoted.getId())).thenReturn(Optional.of(demoted));
        when(users.findByRole("ADMIN")).thenReturn(List.of(admin));

        assertEquals(List.of(admin), service.approversOf(employee));
    }

    @Test
    void notificationsAreStampedInCompanyTime() {
        stubSave();
        UUID userId = UUID.randomUUID();

        service.notifyUser(userId, "T", "B", "/leave");

        verify(repository).save(org.mockito.ArgumentMatchers.argThat(entity ->
                LocalDateTime.parse("2026-11-23T10:00:00").equals(entity.getCreatedAt())));
    }

    @Test
    void insideATransactionThePushWaitsForTheCommit() {
        stubSave();
        UUID userId = UUID.randomUUID();
        TransactionSynchronizationManager.initSynchronization();

        service.notifyUser(userId, "T", "B", "/leave");
        verify(socket, never()).push(eq(userId), any());

        for (TransactionSynchronization synchronization : TransactionSynchronizationManager.getSynchronizations()) {
            synchronization.afterCommit();
        }
        verify(socket).push(eq(userId), any());
    }

    @Test
    void outsideATransactionThePushIsImmediate() {
        stubSave();
        UUID userId = UUID.randomUUID();

        service.notifyUser(userId, "T", "B", "/leave");

        verify(socket).push(eq(userId), any());
    }
}
