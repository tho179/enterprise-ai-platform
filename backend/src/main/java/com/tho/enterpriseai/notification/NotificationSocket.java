package com.tho.enterpriseai.notification;

import com.tho.enterpriseai.security.JwtService;
import com.tho.enterpriseai.user.User;
import com.tho.enterpriseai.user.UserRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketHandler;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;
import org.springframework.web.socket.server.HandshakeInterceptor;
import org.springframework.web.util.UriComponentsBuilder;
import tools.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * /ws/notifications: pushes each new notification to the browser tabs of its
 * recipient, so a manager sees a leave request (and an employee its decision)
 * without reloading. The notifications table stays the source of truth: a user
 * offline at the time finds the notification in the bell on the next visit.
 *
 * The browser cannot set an Authorization header on a WebSocket, so the JWT
 * comes as the "token" query parameter and is checked during the handshake.
 */
@Component
public class NotificationSocket extends TextWebSocketHandler implements HandshakeInterceptor {

    private static final Logger logger = LoggerFactory.getLogger(NotificationSocket.class);
    private static final String USER_ID = "userId";

    private final JwtService jwtService;
    private final UserRepository userRepository;
    private final ObjectMapper json;
    private final Map<UUID, Set<WebSocketSession>> sessions = new ConcurrentHashMap<>();

    public NotificationSocket(JwtService jwtService, UserRepository userRepository, ObjectMapper json) {
        this.jwtService = jwtService;
        this.userRepository = userRepository;
        this.json = json;
    }

    // ------------------------------------------------------------------ handshake

    @Override
    public boolean beforeHandshake(ServerHttpRequest request, ServerHttpResponse response,
                                   WebSocketHandler handler, Map<String, Object> attributes) {
        String token = UriComponentsBuilder.fromUri(request.getURI()).build().getQueryParams().getFirst("token");
        Optional<User> user = authenticate(token);
        user.ifPresent(found -> attributes.put(USER_ID, found.getId()));
        return user.isPresent();
    }

    @Override
    public void afterHandshake(ServerHttpRequest request, ServerHttpResponse response,
                               WebSocketHandler handler, Exception exception) {
    }

    Optional<User> authenticate(String token) {
        if (token == null || token.isBlank()) {
            return Optional.empty();
        }
        try {
            String email = jwtService.extractEmail(token);
            if (email == null || !jwtService.isTokenValid(token, email)) {
                return Optional.empty();
            }
            return userRepository.findByEmail(email).filter(User::isActive);
        } catch (RuntimeException invalidToken) {
            return Optional.empty();
        }
    }

    // ------------------------------------------------------------------ sessions

    @Override
    public void afterConnectionEstablished(WebSocketSession session) {
        UUID userId = (UUID) session.getAttributes().get(USER_ID);
        sessions.computeIfAbsent(userId, key -> ConcurrentHashMap.newKeySet()).add(session);
    }

    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) {
        UUID userId = (UUID) session.getAttributes().get(USER_ID);
        Set<WebSocketSession> open = sessions.get(userId);
        if (open != null) {
            open.remove(session);
            if (open.isEmpty()) {
                sessions.remove(userId, open);
            }
        }
    }

    int openSessions(UUID userId) {
        Set<WebSocketSession> open = sessions.get(userId);
        return open == null ? 0 : open.size();
    }

    // ------------------------------------------------------------------ push

    /** Sends after the surrounding transaction commits, so the browser never sees a rolled-back event. */
    public void push(UUID userId, NotificationDto notification) {
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    send(userId, notification);
                }
            });
        } else {
            send(userId, notification);
        }
    }

    void send(UUID userId, NotificationDto notification) {
        Set<WebSocketSession> open = sessions.get(userId);
        if (open == null || open.isEmpty()) {
            return;
        }
        TextMessage message;
        try {
            message = new TextMessage(json.writeValueAsString(Map.of("type", "notification", "notification", notification)));
        } catch (RuntimeException exception) {
            logger.warn("Could not serialise a notification: {}", exception.getMessage());
            return;
        }
        for (WebSocketSession session : open) {
            try {
                synchronized (session) {   // a session must not be written by two threads at once
                    if (session.isOpen()) {
                        session.sendMessage(message);
                    }
                }
            } catch (IOException | IllegalStateException exception) {
                logger.debug("Dropping a closed notification socket: {}", exception.getMessage());
            }
        }
    }
}
