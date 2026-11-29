package com.tho.enterpriseai.notification;

import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.junit.jupiter.api.Test;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import tools.jackson.databind.json.JsonMapper;

import java.time.Instant;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class NotificationSocketTest {

    private final JwtService jwt = mock(JwtService.class);
    private final UserRepository users = mock(UserRepository.class);
    private final NotificationSocket socket = new NotificationSocket(jwt, users, JsonMapper.builder().build());

    private final User employee = User.builder().id(UUID.randomUUID()).fullName("A").email("nva@congty.vn")
            .role("EMPLOYEE").active(true).build();

    @Test
    void onlyAValidTokenOfAnActiveAccountOpensASocket() {
        when(jwt.verify("good")).thenReturn(new JwtService.TokenClaims(
                employee.getId(), "nva@congty.vn", "A", "EMPLOYEE", Instant.now()));
        when(jwt.verify("forged")).thenThrow(new IllegalArgumentException("bad signature"));
        when(users.findByEmail("nva@congty.vn")).thenReturn(Optional.of(employee));

        assertTrue(socket.authenticate("good").isPresent());
        assertTrue(socket.authenticate("forged").isEmpty());
        assertTrue(socket.authenticate(null).isEmpty());

        employee.setActive(false);
        assertTrue(socket.authenticate("good").isEmpty());
    }

    @Test
    void aNotificationReachesEveryOpenTabOfItsRecipientOnly() throws Exception {
        WebSocketSession tab1 = session(employee.getId());
        WebSocketSession tab2 = session(employee.getId());
        WebSocketSession someoneElse = session(UUID.randomUUID());
        socket.afterConnectionEstablished(tab1);
        socket.afterConnectionEstablished(tab2);
        socket.afterConnectionEstablished(someoneElse);

        socket.send(employee.getId(), new NotificationDto(UUID.randomUUID(), "Đơn nghỉ phép đã được duyệt", "b",
                "/leave", false, LocalDateTime.parse("2026-11-23T10:00:00")));

        verify(tab1).sendMessage(any(TextMessage.class));
        verify(tab2).sendMessage(any(TextMessage.class));
        verify(someoneElse, never()).sendMessage(any());

        socket.afterConnectionClosed(tab1, CloseStatus.NORMAL);
        socket.afterConnectionClosed(tab2, CloseStatus.NORMAL);
        assertEquals(0, socket.openSessions(employee.getId()));
    }

    private static WebSocketSession session(UUID userId) {
        WebSocketSession session = mock(WebSocketSession.class);
        Map<String, Object> attributes = new HashMap<>(Map.of("userId", userId));
        when(session.getAttributes()).thenReturn(attributes);
        when(session.isOpen()).thenReturn(true);
        return session;
    }
}
