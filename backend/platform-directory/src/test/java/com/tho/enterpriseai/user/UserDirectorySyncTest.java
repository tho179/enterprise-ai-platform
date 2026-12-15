package com.tho.enterpriseai.user;

import com.tho.enterpriseai.config.ServiceClients;
import com.tho.enterpriseai.messaging.EventEnvelope;
import com.tho.enterpriseai.messaging.Events;
import com.tho.enterpriseai.messaging.InboxGuard;
import com.tho.enterpriseai.messaging.ProcessedEventRepository;
import io.micrometer.observation.ObservationRegistry;
import org.junit.jupiter.api.Test;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageProperties;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

/** The account copy takes each user.upserted event as the account's whole current state. */
class UserDirectorySyncTest {

    private static final UUID DEPARTMENT = UUID.randomUUID();
    private static final UUID HEAD = UUID.randomUUID();

    private final ObjectMapper json = JsonMapper.builder().build();
    private final UserRepository users = mock(UserRepository.class);
    private final InboxGuard inbox = new InboxGuard(mock(ProcessedEventRepository.class), json, Clock.systemUTC());
    // Port 9 is the discard port: nothing answers, so the on-demand fetch fails fast.
    private final UserDirectorySync sync = new UserDirectorySync(users, inbox, new ServiceClients(ObservationRegistry.NOOP, "t"), "http://127.0.0.1:9");

    private Events.UserUpserted account(UUID id, String role, boolean active) {
        return new Events.UserUpserted(id, "Nguyễn Văn A", "nva@congty.vn", role, active, UUID.randomUUID(),
                "Chuyên viên", "Kế toán", "0900", false, null, LocalDateTime.now(), LocalDateTime.now(),
                DEPARTMENT, HEAD);
    }

    private Message message(Events.UserUpserted account) {
        EventEnvelope envelope = new EventEnvelope(UUID.randomUUID(), Events.USER_UPSERTED, "identity-service",
                Instant.now(), null, json.valueToTree(account));
        return new Message(json.writeValueAsString(envelope).getBytes(StandardCharsets.UTF_8), new MessageProperties());
    }

    @Test
    void aNewAccountIsAddedAndAChangeOverwritesTheCopy() {
        UUID id = UUID.randomUUID();
        when(users.findById(id)).thenReturn(Optional.empty());
        when(users.save(any(User.class))).thenAnswer(call -> call.getArgument(0));

        sync.onUserUpserted(message(account(id, "EMPLOYEE", true)));

        User existing = User.builder().id(id).email("nva@congty.vn").fullName("cũ").role("EMPLOYEE").active(true).build();
        when(users.findById(id)).thenReturn(Optional.of(existing));
        sync.onUserUpserted(message(account(id, "MANAGER", false)));

        assertEquals("MANAGER", existing.getRole());
        assertEquals(DEPARTMENT, existing.getDepartmentId());
        assertEquals(HEAD, existing.getDepartmentHeadId());
        assertFalse(existing.isActive());
        assertEquals("Nguyễn Văn A", existing.getFullName());
        assertEquals("Kế toán", existing.getDepartment());
    }

    @Test
    void whenIdentityIsUnreachableAMissingAccountIsSimplyNotFound() {
        assertTrue(sync.fetch("nobody@congty.vn").isEmpty());
    }
}
