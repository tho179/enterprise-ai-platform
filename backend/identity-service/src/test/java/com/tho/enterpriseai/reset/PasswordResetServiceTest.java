package com.tho.enterpriseai.reset;

import com.tho.enterpriseai.messaging.EventPublisher;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.web.server.ResponseStatusException;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class PasswordResetServiceTest {

    private final PasswordResetRequestRepository requests = mock(PasswordResetRequestRepository.class);
    private final UserRepository users = mock(UserRepository.class);
    private final EventPublisher events = mock(EventPublisher.class);
    private final Clock clock = Clock.fixed(Instant.parse("2026-12-03T09:00:00Z"), ZoneId.of("Asia/Ho_Chi_Minh"));
    private final PasswordResetService service = new PasswordResetService(requests, users, events, clock);

    private User employee;

    @BeforeEach
    void setUp() {
        employee = User.builder().id(UUID.randomUUID()).fullName("Nguyễn Văn A").email("nva@congty.vn")
                .role("EMPLOYEE").active(true).build();
        when(users.findByEmailIgnoreCase(anyString())).thenReturn(Optional.empty());
        when(users.findByEmailIgnoreCase("nva@congty.vn")).thenReturn(Optional.of(employee));
        when(requests.findByUserIdAndStatus(any(), eq(PasswordResetRequestEntity.PENDING))).thenReturn(List.of());
    }

    @Test
    void anActiveAccountGetsARequestAndTheAdministratorsAreTold() {
        service.request("  nva@congty.vn ", "Gọi giúp tôi số máy lẻ 214");

        ArgumentCaptor<PasswordResetRequestEntity> saved = ArgumentCaptor.forClass(PasswordResetRequestEntity.class);
        verify(requests).save(saved.capture());
        assertEquals(employee.getId(), saved.getValue().getUserId());
        assertEquals(PasswordResetRequestEntity.PENDING, saved.getValue().getStatus());
        assertEquals("Gọi giúp tôi số máy lẻ 214", saved.getValue().getNote());
        verify(events).publish(eq(Events.NOTIFICATION_REQUESTED), argThat(payload ->
                payload instanceof Events.NotificationRequested request
                        && request.userId() == null && request.roles().equals(List.of("ADMIN"))
                        && request.body().contains("nva@congty.vn")));
    }

    @Test
    void unknownAndLockedAddressesLeaveNoTrace() {
        service.request("ai-do@congty.vn", null);
        employee.setActive(false);
        service.request("nva@congty.vn", null);

        verify(requests, never()).save(any());
        verify(events, never()).publish(any(), any());
    }

    @Test
    void tooManyRequestsInAnHourAreDropped() {
        when(requests.countByUserIdAndRequestedAtAfter(eq(employee.getId()), any()))
                .thenReturn((long) PasswordResetService.HOURLY_LIMIT);

        service.request("nva@congty.vn", null);

        verify(requests, never()).save(any());
    }

    @Test
    void aSecondRequestRefreshesTheOpenOneWithoutTellingAgain() {
        PasswordResetRequestEntity open = PasswordResetRequestEntity.builder().id(UUID.randomUUID())
                .userId(employee.getId()).status(PasswordResetRequestEntity.PENDING).build();
        when(requests.findByUserIdAndStatus(employee.getId(), PasswordResetRequestEntity.PENDING)).thenReturn(List.of(open));

        service.request("nva@congty.vn", "Lần hai");

        verify(requests).save(open);
        assertEquals("Lần hai", open.getNote());
        verify(events, never()).publish(any(), any());
    }

    @Test
    void theResetClosesTheRequestAndAHandledOneCannotBeRejected() {
        PasswordResetRequestEntity open = PasswordResetRequestEntity.builder().id(UUID.randomUUID())
                .userId(employee.getId()).status(PasswordResetRequestEntity.PENDING).build();
        when(requests.findByUserIdAndStatus(employee.getId(), PasswordResetRequestEntity.PENDING)).thenReturn(List.of(open));
        when(requests.findById(open.getId())).thenReturn(Optional.of(open));

        service.closeFor(employee.getId(), "Quản trị");

        assertEquals(PasswordResetRequestEntity.DONE, open.getStatus());
        assertEquals("Quản trị", open.getHandledBy());
        assertThrows(ResponseStatusException.class, () -> service.reject(open.getId(), "x", "Quản trị"));
    }
}
